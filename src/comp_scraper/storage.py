from __future__ import annotations

import csv
import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

from comp_scraper.schema import CompRecord


@dataclass
class RunInfo:
    run_id: str
    started_at: str
    config_hash: str
    git_sha: Optional[str]
    status: str


def connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS runs (
            run_id TEXT PRIMARY KEY,
            started_at TEXT,
            config_hash TEXT,
            git_sha TEXT,
            status TEXT
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS raw_responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT,
            source_name TEXT,
            request_url TEXT,
            status_code INTEGER,
            path_to_body TEXT
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS comps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT,
            record_id TEXT,
            scraped_at TEXT,
            source_name TEXT,
            source_type TEXT,
            source_url TEXT,
            market_name TEXT,
            property_name TEXT,
            address_line1 TEXT,
            address_line2 TEXT,
            city TEXT,
            state TEXT,
            postal_code TEXT,
            county TEXT,
            latitude REAL,
            longitude REAL,
            asset_type TEXT,
            transaction_status TEXT,
            transaction_date TEXT,
            price_total REAL,
            price_per_unit REAL,
            price_per_sf REAL,
            cap_rate REAL,
            noi REAL,
            units INTEGER,
            rentable_sf REAL,
            land_sf REAL,
            year_built INTEGER,
            class_rating TEXT,
            occupancy REAL,
            rent_avg REAL,
            rent_psf REAL,
            broker_name TEXT,
            brokerage TEXT,
            seller TEXT,
            buyer TEXT,
            notes TEXT,
            raw_fields TEXT,
            confidence TEXT,
            duplicate_of TEXT,
            duplicate_reason TEXT,
            potential_duplicate INTEGER
        )
        """
    )
    conn.commit()


def insert_run(conn: sqlite3.Connection, run: RunInfo) -> None:
    conn.execute(
        """
        INSERT INTO runs (run_id, started_at, config_hash, git_sha, status)
        VALUES (?, ?, ?, ?, ?)
        """,
        (run.run_id, run.started_at, run.config_hash, run.git_sha, run.status),
    )
    conn.commit()


def update_run_status(conn: sqlite3.Connection, run_id: str, status: str) -> None:
    conn.execute("UPDATE runs SET status = ? WHERE run_id = ?", (status, run_id))
    conn.commit()


def insert_raw_response(
    conn: sqlite3.Connection,
    run_id: str,
    source_name: str,
    request_url: str,
    status_code: int,
    path_to_body: str,
) -> None:
    conn.execute(
        """
        INSERT INTO raw_responses (run_id, source_name, request_url, status_code, path_to_body)
        VALUES (?, ?, ?, ?, ?)
        """,
        (run_id, source_name, request_url, status_code, path_to_body),
    )
    conn.commit()


def _decimal_to_float(value):
    if value is None:
        return None
    return float(value)


def insert_comps(conn: sqlite3.Connection, run_id: str, records: Iterable[CompRecord]) -> None:
    cursor = conn.cursor()
    for record in records:
        cursor.execute(
            """
            INSERT INTO comps (
                run_id, record_id, scraped_at, source_name, source_type, source_url,
                market_name, property_name, address_line1, address_line2, city, state,
                postal_code, county, latitude, longitude, asset_type, transaction_status,
                transaction_date, price_total, price_per_unit, price_per_sf, cap_rate, noi,
                units, rentable_sf, land_sf, year_built, class_rating, occupancy, rent_avg,
                rent_psf, broker_name, brokerage, seller, buyer, notes, raw_fields, confidence,
                duplicate_of, duplicate_reason, potential_duplicate
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                record.record_id,
                record.scraped_at,
                record.source_name,
                record.source_type,
                record.source_url,
                record.market_name,
                record.property_name,
                record.address_line1,
                record.address_line2,
                record.city,
                record.state,
                record.postal_code,
                record.county,
                record.latitude,
                record.longitude,
                record.asset_type,
                record.transaction_status,
                record.transaction_date,
                _decimal_to_float(record.price_total),
                _decimal_to_float(record.price_per_unit),
                _decimal_to_float(record.price_per_sf),
                _decimal_to_float(record.cap_rate),
                _decimal_to_float(record.noi),
                record.units,
                _decimal_to_float(record.rentable_sf),
                _decimal_to_float(record.land_sf),
                record.year_built,
                record.class_rating,
                _decimal_to_float(record.occupancy),
                _decimal_to_float(record.rent_avg),
                _decimal_to_float(record.rent_psf),
                record.broker_name,
                record.brokerage,
                record.seller,
                record.buyer,
                record.notes,
                json.dumps(record.raw_fields),
                json.dumps(record.confidence) if record.confidence else None,
                record.duplicate_of,
                record.duplicate_reason,
                1 if record.potential_duplicate else 0 if record.potential_duplicate is not None else None,
            ),
        )
    conn.commit()


def export_csv(path: Path, records: Iterable[CompRecord]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    records = list(records)
    if not records:
        return
    fieldnames = list(records[0].model_dump().keys())
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            writer.writerow(record.model_dump())
