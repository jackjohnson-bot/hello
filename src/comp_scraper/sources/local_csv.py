from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, List

import httpx

from comp_scraper.sources.base import BaseSource, RawResponse, RequestSpec


class LocalCSVSource(BaseSource):
    name = "local_csv"
    source_type = "listing"

    def __init__(self, csv_path: str) -> None:
        self.csv_path = Path(csv_path)

    def build_requests(self, market_spec: Any) -> List[RequestSpec]:
        return [RequestSpec(url=str(self.csv_path))]

    def fetch(self, request: RequestSpec, client: httpx.Client, out_dir: Path) -> RawResponse:
        text = Path(request.url).read_text(encoding="utf-8")
        body_path = out_dir / Path(request.url).name
        body_path.write_text(text, encoding="utf-8")
        return RawResponse(
            source_name=self.name,
            request=request,
            status_code=200,
            body_path=body_path,
            text=text,
        )

    def parse(self, raw_response: RawResponse) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        reader = csv.DictReader(raw_response.text.splitlines())
        for row in reader:
            rows.append(row)
        return rows
