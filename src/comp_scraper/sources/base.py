from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx


@dataclass
class RequestSpec:
    url: str
    method: str = "GET"
    headers: Optional[Dict[str, str]] = None
    params: Optional[Dict[str, Any]] = None


@dataclass
class RawResponse:
    source_name: str
    request: RequestSpec
    status_code: int
    body_path: Path
    text: str


class BaseSource:
    name: str = "base"
    source_type: str = "unknown"

    def build_requests(self, market_spec: Any) -> List[RequestSpec]:
        raise NotImplementedError

    def fetch(self, request: RequestSpec, client: httpx.Client, out_dir: Path) -> RawResponse:
        response = client.request(
            request.method,
            request.url,
            headers=request.headers,
            params=request.params,
        )
        body_path = out_dir / f"{self.name}_{abs(hash(request.url))}.txt"
        body_path.write_text(response.text, encoding="utf-8")
        return RawResponse(
            source_name=self.name,
            request=request,
            status_code=response.status_code,
            body_path=body_path,
            text=response.text,
        )

    def parse(self, raw_response: RawResponse) -> List[Dict[str, Any]]:
        raise NotImplementedError
