# CRE Comp Scraper + Normalizer

Production-grade tooling to normalize comparable sales, listings, and lease records into a clean dataset for analysis. The tool **only works with explicit, compliant sources**, and defaults to LocalCSVSource so you can import exports from platforms that allow data export.

## Features
- Pydantic validated configuration and normalized schema
- LocalCSVSource for compliant exports (default)
- TemplateSource for building new adapters from HTML fixtures
- SQLite storage with run tracking and raw response archive
- CSV export and rich CLI reporting
- Deduplication with stable IDs and fuzzy address matching

## Installation
```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Quickstart (LocalCSVSource)
```bash
comp-scraper init --path outputs
comp-scraper validate --config example_configs/market_config.yaml
comp-scraper scrape --config example_configs/market_config.yaml --sources local_csv --out outputs/comps.csv
```
If you omit `--sources`, the CLI defaults to `local_csv` sources only.

## Adding a New Source Adapter (Compliant Only)
1. Create `src/comp_scraper/sources/my_source.py` extending `BaseSource`.
2. Ensure the source is explicitly allowed for programmatic access (robots.txt, TOS, or official API).
3. Implement `build_requests`, `fetch`, and `parse`.
4. Register the source in `scrape.SOURCE_REGISTRY`.

## Storage Choice
SQLite is implemented via Python's built-in `sqlite3` module for simplicity and zero extra dependencies.

## Output Structure
- `outputs/<run_id>/raw/` contains raw response bodies
- `outputs/<run_id>/manifest.json` contains run metadata
- `outputs/<run_id>/parse_log.jsonl` contains parse summaries per request
- `outputs/comps.db` stores runs, raw responses, and normalized comps
- CSV export at `outputs/comps_<run_id>.csv` (or your specified path)

## CLI Usage
```bash
comp-scraper init --path outputs
comp-scraper validate --config example_configs/market_config.yaml
comp-scraper scrape --config example_configs/market_config.yaml --sources local_csv
comp-scraper export --db outputs/comps.db --run-id <id> --format csv --out outputs/export.csv
comp-scraper export --db outputs/comps.db --run-id <id> --format parquet --out outputs/export.parquet
comp-scraper report --db outputs/comps.db --run-id <id>
```

## Troubleshooting
- If you receive validation errors, confirm field names in your CSV match the expected columns.
- If a source requires authentication or blocks automated access, use exports/APIs instead.
- The default rate limit is 1 request/sec per host; adjust with `--rate-limit`.

## Limitations
- This project does **not** bypass paywalls, logins, or anti-bot measures.
- Only sources explicitly allowed by the user are processed programmatically.

See [COMPLIANCE.md](COMPLIANCE.md) for non-negotiable constraints and safe usage.
