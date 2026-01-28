from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import httpx
from bs4 import BeautifulSoup

from comp_scraper.sources.base import BaseSource, RawResponse, RequestSpec


class TemplateSource(BaseSource):
    name = "template_source"
    source_type = "sales"

    def __init__(self, html_path: str) -> None:
        self.html_path = Path(html_path)

    def build_requests(self, market_spec: Any) -> List[RequestSpec]:
        return [RequestSpec(url=str(self.html_path))]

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
        soup = BeautifulSoup(raw_response.text, "lxml")
        rows: List[Dict[str, Any]] = []
        for card in soup.select(".listing"):
            rows.append(
                {
                    "property_name": card.select_one(".name").get_text(strip=True),
                    "address": card.select_one(".address").get_text(strip=True),
                    "city": card.select_one(".city").get_text(strip=True),
                    "state": card.select_one(".state").get_text(strip=True),
                    "postal_code": card.select_one(".zip").get_text(strip=True),
                    "price": card.select_one(".price").get_text(strip=True),
                    "units": card.select_one(".units").get_text(strip=True),
                    "rentable_sf": card.select_one(".sf").get_text(strip=True),
                    "transaction_date": card.select_one(".date").get_text(strip=True),
                    "source_url": card.get("data-url"),
                }
            )
        return rows
