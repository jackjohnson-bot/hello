from __future__ import annotations

import json
import subprocess
import logging
import time
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional

import httpx
from rich.console import Console
from tenacity import retry, stop_after_attempt, wait_exponential

from comp_scraper import __version__
from comp_scraper.config import MarketSpec, RunConfig
from comp_scraper.dedupe import dedupe, stable_record_id
from comp_scraper.normalize import (
    compute_price_per_sf,
    compute_price_per_unit,
    normalize_address,
    normalize_state,
    parse_date,
    parse_money,
)
from comp_scraper.schema import CompRecord
from comp_scraper.sources.base import BaseSource, RawResponse, RequestSpec
from comp_scraper.sources.local_csv import LocalCSVSource
from comp_scraper.sources.template_source import TemplateSource
from comp_scraper.storage import RunInfo

LOGGER = logging.getLogger("comp_scraper")
console = Console()


@dataclass
class ScrapeResult:
    run_info: RunInfo
    records: List[CompRecord]
    raw_responses: List[RawResponse]
    manifest_path: Path


SOURCE_REGISTRY = {
    "local_csv": LocalCSVSource,
    "template_source": TemplateSource,
}


def _build_source(source_config) -> BaseSource:
    if source_config.type not in SOURCE_REGISTRY:
        raise ValueError(f"Unknown source type: {source_config.type}")
    return SOURCE_REGISTRY[source_config.type](**source_config.options)


def _parse_units(value: Optional[str]) -> Optional[int]:
    if not value:
        return None
    try:
        return int(float(value))
    except ValueError:
        return None


def normalize_raw(raw: Dict[str, str], source: BaseSource, market: MarketSpec) -> CompRecord:
    address = normalize_address(raw.get("address") or raw.get("address_line1"))
    state = normalize_state(raw.get("state"))
    price_total = parse_money(raw.get("price") or raw.get("price_total"))
    units = _parse_units(raw.get("units"))
    rentable_sf = parse_money(raw.get("rentable_sf") or raw.get("sf"))
    transaction_date = parse_date(raw.get("transaction_date") or raw.get("date"))

    price_per_unit = compute_price_per_unit(price_total, units)
    price_per_sf = compute_price_per_sf(price_total, rentable_sf)

    record = CompRecord(
        record_id="",
        scraped_at=CompRecord.now_iso(),
        source_name=source.name,
        source_type=source.source_type,
        source_url=raw.get("source_url"),
        market_name=market.market_name,
        property_name=raw.get("property_name"),
        address_line1=address,
        city=raw.get("city"),
        state=state,
        postal_code=raw.get("postal_code"),
        price_total=price_total,
        price_per_unit=price_per_unit,
        price_per_sf=price_per_sf,
        units=units,
        rentable_sf=rentable_sf,
        transaction_date=transaction_date,
        transaction_status=raw.get("transaction_status"),
        asset_type=raw.get("asset_type"),
        raw_fields=raw,
        confidence={
            "address_line1": 0.9 if address else 0.0,
            "price_total": 0.9 if price_total else 0.0,
        },
    )
    record.record_id = stable_record_id(record)
    return record


class RateLimiter:
    def __init__(self, min_interval: float = 1.0) -> None:
        self.min_interval = min_interval
        self._last_call: Dict[str, float] = {}

    def wait(self, host: str) -> None:
        now = time.time()
        last = self._last_call.get(host, 0.0)
        elapsed = now - last
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self._last_call[host] = time.time()


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
def _fetch_with_retry(source: BaseSource, request: RequestSpec, client: httpx.Client, out_dir: Path) -> RawResponse:
    response = source.fetch(request, client, out_dir)
    if response.status_code == 429 or response.status_code >= 500:
        raise httpx.HTTPStatusError(
            f"Retryable status {response.status_code}", request=None, response=None
        )
    return response


def scrape(config: RunConfig, sources: Iterable[str], out_dir: Path, rate_limit: float = 1.0) -> ScrapeResult:
    run_id = uuid.uuid4().hex
    started_at = datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    git_sha = None
    try:
        git_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        git_sha = None
    run_info = RunInfo(run_id=run_id, started_at=started_at, config_hash=config.hash(), git_sha=git_sha, status="running")

    run_dir = out_dir / run_id
    raw_dir = run_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    limiter = RateLimiter(min_interval=rate_limit)

    raw_responses: List[RawResponse] = []
    records: List[CompRecord] = []
    parse_log: List[Dict[str, str | int]] = []

    client = httpx.Client(timeout=10.0, headers={"User-Agent": f"comp-scraper/{__version__}"})

    for source_config in config.sources:
        if sources and source_config.name not in sources:
            continue
        source = _build_source(source_config)
        for request in source.build_requests(config.market):
            host = httpx.URL(request.url).host or "local"
            limiter.wait(host)
            try:
                raw_response = _fetch_with_retry(source, request, client, raw_dir)
                raw_responses.append(raw_response)
                parsed = source.parse(raw_response)
                parse_log.append(
                    {
                        "source": source.name,
                        "request_url": request.url,
                        "records_parsed": len(parsed),
                    }
                )
                records.extend(normalize_raw(raw, source, config.market) for raw in parsed)
            except Exception as exc:
                LOGGER.exception("source_failed", extra={"source": source.name, "error": str(exc)})
                run_info.status = "partial"
                continue

    client.close()

    records = dedupe(records)

    manifest = {
        "run_id": run_id,
        "started_at": started_at,
        "config_hash": run_info.config_hash,
        "git_sha": run_info.git_sha,
        "sources": list(sources),
        "record_count": len(records),
        "status": run_info.status,
    }
    manifest_path = run_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    parse_log_path = run_dir / "parse_log.jsonl"
    parse_log_path.write_text(
        "\n".join(json.dumps(entry) for entry in parse_log), encoding="utf-8"
    )

    return ScrapeResult(run_info=run_info, records=records, raw_responses=raw_responses, manifest_path=manifest_path)
