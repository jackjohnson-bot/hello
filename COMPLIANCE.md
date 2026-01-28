# Compliance Requirements

This project **only** supports data collection from sources that are explicitly allowed for programmatic access by the user. The following rules are mandatory and enforced by design:

## Allowed Access
- Only use sources the user explicitly provides and confirms are permitted for programmatic access.
- Prefer official APIs or export tools; LocalCSVSource is the recommended default.
- Respect robots.txt where applicable and honor published terms of service.

## Prohibited Access
- No bypassing logins, paywalls, CAPTCHAs, anti-bot measures, or access controls.
- No scraping of sources that require authentication unless using an official API or export with user-provided credentials.

## Rate Limiting
- Default rate limiting: 1 request/sec per host (configurable via CLI).
- Retries only for 429/5xx errors using exponential backoff.

## Audit Trail
- Raw responses are stored in `outputs/<run_id>/raw/`.
- A run manifest is stored at `outputs/<run_id>/manifest.json`.
- SQLite runs and raw responses tables maintain a permanent audit trail.

If a source is not explicitly allowed, do **not** scrape it. Use exports or APIs instead.
