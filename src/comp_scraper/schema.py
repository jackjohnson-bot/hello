from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class CompRecord(BaseModel):
    record_id: str
    scraped_at: str
    source_name: str
    source_type: str
    source_url: Optional[str] = None
    market_name: str
    property_name: Optional[str] = None
    address_line1: Optional[str] = None
    address_line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    county: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    asset_type: Optional[str] = None
    transaction_status: Optional[str] = None
    transaction_date: Optional[str] = None
    price_total: Optional[Decimal] = None
    price_per_unit: Optional[Decimal] = None
    price_per_sf: Optional[Decimal] = None
    cap_rate: Optional[Decimal] = None
    noi: Optional[Decimal] = None
    units: Optional[int] = None
    rentable_sf: Optional[Decimal] = None
    land_sf: Optional[Decimal] = None
    year_built: Optional[int] = None
    class_rating: Optional[str] = None
    occupancy: Optional[Decimal] = None
    rent_avg: Optional[Decimal] = None
    rent_psf: Optional[Decimal] = None
    broker_name: Optional[str] = None
    brokerage: Optional[str] = None
    seller: Optional[str] = None
    buyer: Optional[str] = None
    notes: Optional[str] = None
    raw_fields: Dict[str, Any] = Field(default_factory=dict)
    confidence: Optional[Dict[str, float]] = None
    duplicate_of: Optional[str] = None
    duplicate_reason: Optional[str] = None
    potential_duplicate: Optional[bool] = None

    @classmethod
    def now_iso(cls) -> str:
        return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
