from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict, List, Optional

import yaml
from pydantic import BaseModel, Field, ValidationError, field_validator


class GeographySpec(BaseModel):
    cities: Optional[List[str]] = None
    county: Optional[str] = None
    radius_miles: Optional[float] = None
    center_lat: Optional[float] = None
    center_lon: Optional[float] = None

    @field_validator("cities")
    @classmethod
    def normalize_cities(cls, value: Optional[List[str]]) -> Optional[List[str]]:
        if value is None:
            return value
        return [city.strip() for city in value if city.strip()]


class MarketSpec(BaseModel):
    market_name: str
    geography: GeographySpec
    asset_types: Optional[List[str]] = None
    date_range: Optional[Dict[str, str]] = None
    unit_range: Optional[Dict[str, int]] = None
    year_built_range: Optional[Dict[str, int]] = None
    price_range: Optional[Dict[str, float]] = None
    keywords: Optional[Dict[str, List[str]]] = None


class SourceConfig(BaseModel):
    name: str
    type: str
    options: Dict[str, str | int | float | bool] = Field(default_factory=dict)


class RunConfig(BaseModel):
    market: MarketSpec
    sources: List[SourceConfig]

    def hash(self) -> str:
        raw = json.dumps(self.model_dump(), sort_keys=True)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def load_config(path: Path) -> RunConfig:
    data = yaml.safe_load(path.read_text())
    try:
        return RunConfig.model_validate(data)
    except ValidationError as exc:
        raise ValueError(str(exc)) from exc
