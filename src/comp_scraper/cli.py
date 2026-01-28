from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import logging
from pathlib import Path
from statistics import median
from typing import List

from rich.console import Console
from rich.table import Table

from comp_scraper.config import RunConfig, load_config
from comp_scraper.scrape import scrape
from comp_scraper.storage import (
    RunInfo,
    connect,
    export_csv,
    init_db,
    insert_comps,
    insert_raw_response,
    insert_run,
    update_run_status,
)

console = Console()

logging.basicConfig(level=logging.INFO)


def _parse_sources(value: str) -> List[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def cmd_init(args: argparse.Namespace) -> None:
    target = Path(args.path)
    target.mkdir(parents=True, exist_ok=True)
    (target / "raw").mkdir(exist_ok=True)
    (target / "outputs").mkdir(exist_ok=True)
    example_dir = Path("example_configs")
    if example_dir.exists():
        for file_path in example_dir.iterdir():
            if file_path.is_file():
                dest = target / file_path.name
                if not dest.exists():
                    dest.write_text(file_path.read_text(encoding="utf-8"), encoding="utf-8")
    console.print(f"Initialized output folder at {target}")


def cmd_validate(args: argparse.Namespace) -> None:
    config = load_config(Path(args.config))
    console.print("Config validated:")
    console.print_json(json.dumps(config.model_dump(), indent=2))


def cmd_scrape(args: argparse.Namespace) -> None:
    config = load_config(Path(args.config))
    if args.sources and args.all_sources:
        raise SystemExit("Use either --sources or --all-sources")
    selected_sources = _parse_sources(args.sources) if args.sources else []
    if args.all_sources:
        selected_sources = [source.name for source in config.sources]
    if not selected_sources:
        selected_sources = [source.name for source in config.sources if source.type == "local_csv"]
    if not selected_sources:
        raise SystemExit("No compliant sources selected. Use LocalCSVSource or --all-sources with explicit approval.")

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    db_path = out_dir / "comps.db"

    result = scrape(config, selected_sources, out_dir=out_dir, rate_limit=args.rate_limit)

    conn = connect(db_path)
    init_db(conn)
    insert_run(conn, result.run_info)
    for raw_response in result.raw_responses:
        insert_raw_response(
            conn,
            result.run_info.run_id,
            raw_response.source_name,
            raw_response.request.url,
            raw_response.status_code,
            str(raw_response.body_path),
        )
    insert_comps(conn, result.run_info.run_id, result.records)
    update_run_status(conn, result.run_info.run_id, result.run_info.status)

    export_path = Path(args.out) if args.out else out_dir / f"comps_{result.run_info.run_id}.csv"
    export_csv(export_path, result.records)

    console.print(f"Saved CSV to {export_path}")
    console.print(f"Run manifest: {result.manifest_path}")


def cmd_export(args: argparse.Namespace) -> None:
    db_path = Path(args.db)
    conn = connect(db_path)
    rows = conn.execute("SELECT * FROM comps WHERE run_id = ?", (args.run_id,)).fetchall()
    if not rows:
        console.print("No records found for run")
        return
    records = [dict(row) for row in rows]
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if args.format == "csv":
        if records:
            with out_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=records[0].keys())
                writer.writeheader()
                for record in records:
                    writer.writerow(record)
    elif args.format == "parquet":
        if importlib.util.find_spec("pandas") is None:
            raise SystemExit("Parquet export requires pandas and pyarrow installed.")
        import pandas as pd  # type: ignore
        pd.DataFrame(records).to_parquet(out_path, index=False)
    console.print(f"Exported {len(records)} records to {out_path}")


def cmd_report(args: argparse.Namespace) -> None:
    db_path = Path(args.db)
    conn = connect(db_path)
    rows = conn.execute("SELECT * FROM comps WHERE run_id = ?", (args.run_id,)).fetchall()
    if not rows:
        console.print("No records found")
        return

    table = Table(title=f"Run {args.run_id} Summary")
    table.add_column("Metric")
    table.add_column("Value")

    prices = [row["price_per_unit"] for row in rows if row["price_per_unit"] is not None]
    ppsf = [row["price_per_sf"] for row in rows if row["price_per_sf"] is not None]
    cap_rates = [row["cap_rate"] for row in rows if row["cap_rate"] is not None]

    table.add_row("Record count", str(len(rows)))
    if prices:
        table.add_row("Price/Unit min", f"{min(prices):.2f}")
        table.add_row("Price/Unit median", f"{median(prices):.2f}")
        table.add_row("Price/Unit max", f"{max(prices):.2f}")
    if ppsf:
        table.add_row("Price/SF min", f"{min(ppsf):.2f}")
        table.add_row("Price/SF median", f"{median(ppsf):.2f}")
        table.add_row("Price/SF max", f"{max(ppsf):.2f}")
    if cap_rates:
        table.add_row("Cap rate min", f"{min(cap_rates):.2f}")
        table.add_row("Cap rate median", f"{median(cap_rates):.2f}")
        table.add_row("Cap rate max", f"{max(cap_rates):.2f}")

    console.print(table)

    status_counts = {}
    asset_counts = {}
    for row in rows:
        status = row["transaction_status"] or "unknown"
        asset = row["asset_type"] or "unknown"
        status_counts[status] = status_counts.get(status, 0) + 1
        asset_counts[asset] = asset_counts.get(asset, 0) + 1

    status_table = Table(title="Counts by Transaction Status")
    status_table.add_column("Status")
    status_table.add_column("Count")
    for status, count in sorted(status_counts.items()):
        status_table.add_row(status, str(count))
    console.print(status_table)

    asset_table = Table(title="Counts by Asset Type")
    asset_table.add_column("Asset Type")
    asset_table.add_column("Count")
    for asset, count in sorted(asset_counts.items()):
        asset_table.add_row(asset, str(count))
    console.print(asset_table)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="comp-scraper")
    sub = parser.add_subparsers(dest="command", required=True)

    init_cmd = sub.add_parser("init", help="initialize output folders")
    init_cmd.add_argument("--path", default="outputs", help="output directory")
    init_cmd.set_defaults(func=cmd_init)

    validate_cmd = sub.add_parser("validate", help="validate config file")
    validate_cmd.add_argument("--config", required=True)
    validate_cmd.set_defaults(func=cmd_validate)

    scrape_cmd = sub.add_parser("scrape", help="run scraping pipeline")
    scrape_cmd.add_argument("--config", required=True)
    scrape_cmd.add_argument("--sources", help="comma-separated source names")
    scrape_cmd.add_argument("--all-sources", action="store_true")
    scrape_cmd.add_argument("--out", help="output CSV path")
    scrape_cmd.add_argument("--output-dir", default="outputs")
    scrape_cmd.add_argument("--rate-limit", type=float, default=1.0)
    scrape_cmd.set_defaults(func=cmd_scrape)

    export_cmd = sub.add_parser("export", help="export run data")
    export_cmd.add_argument("--db", default="outputs/comps.db")
    export_cmd.add_argument("--run-id", required=True)
    export_cmd.add_argument("--format", choices=["csv", "parquet"], default="csv")
    export_cmd.add_argument("--out", required=True)
    export_cmd.set_defaults(func=cmd_export)

    report_cmd = sub.add_parser("report", help="report summary stats")
    report_cmd.add_argument("--db", default="outputs/comps.db")
    report_cmd.add_argument("--run-id", required=True)
    report_cmd.set_defaults(func=cmd_report)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
