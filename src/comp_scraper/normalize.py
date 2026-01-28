from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Optional

ADDRESS_SUFFIXES = {
    "STREET": "ST",
    "ST": "ST",
    "AVENUE": "AVE",
    "AVE": "AVE",
    "ROAD": "RD",
    "RD": "RD",
    "BOULEVARD": "BLVD",
    "BLVD": "BLVD",
    "DRIVE": "DR",
    "DR": "DR",
    "LANE": "LN",
    "LN": "LN",
    "COURT": "CT",
    "CT": "CT",
}

MONEY_RE = re.compile(r"[-+]?[\d,.]+")


def normalize_state(state: Optional[str]) -> Optional[str]:
    if not state:
        return None
    return re.sub(r"[^A-Za-z]", "", state).upper()[:2]


def normalize_address(address: Optional[str]) -> Optional[str]:
    if not address:
        return None
    cleaned = re.sub(r"[\.,]", "", address).strip().upper()
    parts = cleaned.split()
    normalized = []
    for part in parts:
        normalized.append(ADDRESS_SUFFIXES.get(part, part))
    return " ".join(normalized)


def parse_money(value: Optional[str]) -> Optional[Decimal]:
    if value is None:
        return None
    text = value.strip()
    if not text:
        return None
    match = MONEY_RE.search(text.replace("$", ""))
    if not match:
        return None
    number = match.group(0).replace(",", "")
    try:
        return Decimal(number)
    except InvalidOperation:
        return None


def parse_date(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def compute_price_per_unit(price_total: Optional[Decimal], units: Optional[int]) -> Optional[Decimal]:
    if price_total is None or not units:
        return None
    try:
        return price_total / Decimal(units)
    except (InvalidOperation, ZeroDivisionError):
        return None


def compute_price_per_sf(price_total: Optional[Decimal], rentable_sf: Optional[Decimal]) -> Optional[Decimal]:
    if price_total is None or not rentable_sf:
        return None
    try:
        return price_total / rentable_sf
    except (InvalidOperation, ZeroDivisionError):
        return None
