from __future__ import annotations

import hashlib
from difflib import SequenceMatcher
from typing import Iterable, List

from comp_scraper.schema import CompRecord


def stable_record_id(record: CompRecord) -> str:
    key_parts = [
        record.address_line1 or "",
        record.city or "",
        record.state or "",
        record.postal_code or "",
        record.transaction_date or "",
        record.source_name,
        record.source_url or "",
    ]
    raw = "|".join(part.lower().strip() for part in key_parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _similar(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def dedupe(records: Iterable[CompRecord]) -> List[CompRecord]:
    records = list(records)
    seen = {}
    for record in records:
        if record.record_id in seen:
            record.duplicate_of = seen[record.record_id]
            record.duplicate_reason = "exact_id_match"
            record.potential_duplicate = True
        else:
            seen[record.record_id] = record.record_id
    for idx, record in enumerate(records):
        if record.duplicate_of:
            continue
        for other in records[:idx]:
            if other.record_id == record.record_id:
                continue
            addr_a = (record.address_line1 or "") + (record.postal_code or "")
            addr_b = (other.address_line1 or "") + (other.postal_code or "")
            if addr_a and addr_b and _similar(addr_a, addr_b) > 0.92:
                record.duplicate_of = other.record_id
                record.duplicate_reason = "fuzzy_address_match"
                record.potential_duplicate = True
                break
    return records
