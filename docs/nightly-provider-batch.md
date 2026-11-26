# Nightly provider batch runner

## Purpose

`scripts.market.run_provider_batch` runs incremental OHLCV sync one ticker at a
time. By default it reads the already-imported active issuer universe from
`idx_issuer_universe` in PostgreSQL, so a nightly run does not require an
operator to provide a CSV/XLSX file each time. An optional current official
CSV/XLSX file can override the database universe for a controlled import run.

The runner isolates provider failures: a failed ticker is retried and recorded,
then the runner continues with the next ticker. A JSON report records the
universe used, every ticker, attempt, exit code, and bounded stdout/stderr
excerpts.

The runner reuses `scripts.market.sync_market`; it does not create synthetic
prices, change the BEI EOD table, or modify recap schedules/calculations.

## Safety defaults

- The persisted universe is read-only for this runner; only rows marked
  `is_active = TRUE` are selected.
- API.co.id is not enabled implicitly. An operator must pass
  `--enable-api-co-id` for each run after checking provider credentials,
  current quota, and terms.
- Yahoo requires `--allow-unofficial-yahoo` and is intended only for personal
  research; review the provider's terms before use.
- Each ticker is invoked separately. The runner does not bypass the existing
  API.co.id quota meter or pagination checkpoint.
- A non-zero exit is returned if any ticker remains failed after retries.
- The report is operational evidence, not proof that every issuer traded or
  that a provider returned a fresh bar for the current session.

## Limited validation

Start with a small sample against the database-backed universe:

```bash
python -m scripts.market.run_provider_batch \
  --source api.co.id --enable-api-co-id --max-symbols 5 --retries 1
```

Only after confirming API.co.id credentials, terms, and available quota should
an operator omit `--max-symbols` to process the full active universe. Keep the
default one-page limit unless quota and provider pagination requirements have
been reviewed.

An explicit official file may be supplied as the first positional argument:

```bash
python -m scripts.market.run_provider_batch data/import/idx-issuer-universe.csv \
  --source api.co.id --enable-api-co-id --max-symbols 5
```

Yahoo research-only example:

```bash
python -m scripts.market.run_provider_batch \
  --source yahoo.finance --allow-unofficial-yahoo --max-symbols 5
```

## Scheduling

Run this command from the backend environment using the host's existing
scheduler (systemd timer, cron, or Windows Task Scheduler) after the market
session. The database-backed universe removes the need to pass an issuer file
to every scheduled run. Do not schedule it in GitHub Actions against production
databases. Ensure only one batch run is active at a time; deployment-level
single-instance scheduling is required for this runner.

## Remaining external dependency

The official BEI EOD workbook ingestion remains operator-driven until an
authorized, documented automated BEI feed or download integration is
available. Do not scrape the IDX website or treat API.co.id/Yahoo as a
replacement for BEI EOD. The BEI EOD table remains read-only to these OHLCV
provider sync commands.
