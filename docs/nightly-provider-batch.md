# Nightly provider batch runner

## Purpose

`scripts.market.run_provider_batch` runs incremental OHLCV sync one ticker at a
time. This isolates provider failures: a failed ticker is retried and recorded,
then the runner continues with the next ticker. A JSON report records every
ticker, attempt, exit code, and bounded stdout/stderr excerpts.

The runner reuses `scripts.market.sync_market`; it does not create synthetic
prices, change the BEI EOD table, or modify recap schedules/calculations.

## Safety defaults

- API.co.id is not enabled by this runner implicitly. An operator must pass
  `--enable-api-co-id` for each run after checking the provider's current quota.
- Yahoo requires `--allow-unofficial-yahoo` and is intended only for personal
  research; review the provider's terms before use.
- Each ticker is invoked separately. The runner does not bypass the existing
  API.co.id quota meter or pagination checkpoint.
- A non-zero exit is returned if any ticker remains failed after retries.
- The report is operational evidence, not proof that every issuer traded or
  that a provider returned a fresh bar for the current session.

## Dry, limited validation

Use an authorized and current issuer-universe file. Start with a small sample:

```bash
python -m scripts.market.run_provider_batch data/import/idx-issuer-universe.csv \
  --source api.co.id --enable-api-co-id --max-symbols 5 --retries 1
```

Only after confirming API.co.id credentials, terms, and available quota should
an operator omit `--max-symbols` to process the entire file. Keep the default
one-page limit unless quota and provider pagination requirements have been
reviewed.

Yahoo research-only example:

```bash
python -m scripts.market.run_provider_batch data/import/idx-issuer-universe.csv \
  --source yahoo.finance --allow-unofficial-yahoo --max-symbols 5
```

## Scheduling

Run this command from the backend environment using the host's existing
scheduler (systemd timer, cron, or Windows Task Scheduler) after the market
session. Do not schedule it in GitHub Actions against production databases.
Ensure only one batch run is active at a time; the existing per-provider worker
lock remains relevant to the legacy worker, while deployment-level single
instance scheduling is still required for this batch runner.

## Remaining external dependency

The official BEI EOD workbook ingestion remains operator-driven until an
authorized, documented automated BEI feed or download integration is
available. Do not scrape the IDX website or treat API.co.id/Yahoo as a
replacement for BEI EOD. The BEI EOD table remains read-only to these OHLCV
provider sync commands.
