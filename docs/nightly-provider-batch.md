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
prices, change the BEI EOD table, or modify recap schedules/calculations. Before
any provider call it normalizes ticker symbols, rejects malformed/duplicate
symbols, and can enforce an operator-verified universe size with
`--expected-symbol-count N`. This prevents a suddenly truncated or duplicated
issuer master from silently triggering a partial nightly sync. Each
ticker has a bounded execution timeout (default 15 minutes); timed-out tickers
are recorded and retried. The final JSON report is replaced atomically.

Use the companion report checker for monitoring/alert integrations:

```bash
python -m scripts.market.check_provider_batch_report \
  --report data/reports/nightly-provider-sync.json --max-age-minutes 180
```

It exits non-zero if the report is missing/invalid, older than the freshness
limit, has inconsistent counts, or contains failed tickers. It does not contact
the provider or trigger a new sync.

## Safety defaults

- The persisted universe is read-only for this runner; only rows marked
  `is_active = TRUE` are selected.
- Scheduled sync is disabled by default. A Super Admin must enable the selected
  provider in the persistent market-sync settings after verifying credentials,
  quota, and terms. API.co.id and Yahoo each have separate explicit opt-in flags.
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

After verifying the active universe count in the database, operators can add
`--expected-symbol-count N` using that verified count. The runner aborts before
calling the provider if the count changes. Only after confirming API.co.id
credentials, terms, and available quota should an operator omit
`--max-symbols` to process the full active universe. Keep the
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

## Linux systemd deployment template

Templates are provided in `deploy/systemd/`. They include the provider sync
service/timer and a separate report-health service/timer. The health check runs
at 22:00 WIB and fails if the latest batch report is older than 25 hours or
contains failed/inconsistent ticker results. A failed systemd health unit is
visible to host monitoring via `systemctl is-failed
newbiestocks-market-sync-health.service`. They are **not enabled by CI and
are not deployed to any server**. Before installing:

1. Set the service account, checkout path, virtualenv path, report directory,
   and PostgreSQL connectivity to match the target host.
2. Create `/etc/newbiestocks/market-sync.env`, set its owner to the service account
   (`newbiestocks:newbiestocks`) and restrict it to mode `0600`. The settings
   loader expects `APP_ENV=production` plus `PRODUCTION_APP_SECRET_KEY`,
   `PRODUCTION_DATABASE_URL`, `PRODUCTION_CORS_ORIGINS`,
   `PRODUCTION_SESSION_COOKIE_SECURE=true`, and `PRODUCTION_IDX_API_KEY`.
   Optionally set `PRODUCTION_IDX_API_BASE_URL`,
   `PRODUCTION_API_CO_ID_MONTHLY_HIT_LIMIT`, and `PRODUCTION_TZ=Asia/Jakarta`.
   Use a production-only database URL and least-privilege DB account. Never
   commit API keys to the repository or put them in unit files.
3. Confirm `idx_issuer_universe` is populated and inspect the active symbol
   count. Confirm API.co.id credentials, quota, and terms with the account owner.
4. Set the desired IANA timezone (default `Asia/Jakarta`) in the global
   configuration. The systemd timer polls every five minutes and the database
   setting controls the actual run time. The timer is persistent.
5. Configure the global schedule, timezone, provider opt-in, and batch limits
   from the Super Admin market-sync settings page. The systemd timer only polls
   every five minutes; it does not contain the execution time.
6. Create `/var/lib/newbiestocks/reports` writable by the service account and
   ensure the lock path is writable. `flock -n` prevents overlapping runs.
7. First run a five-symbol sample manually and inspect the JSON report. Only
   then enable the systemd timers. After deployment, inspect failures
and review logs:

```bash
systemctl status newbiestocks-market-sync.service newbiestocks-market-sync-health.service
journalctl -u newbiestocks-market-sync.service -u newbiestocks-market-sync-health.service
```

A health-check failure should be investigated before treating the nightly data
as current.

Example installation after adapting the unit files:

```bash
sudo install -m 0644 deploy/systemd/newbiestocks-market-sync.service /etc/systemd/system/
sudo install -m 0644 deploy/systemd/newbiestocks-market-sync.timer /etc/systemd/system/
sudo install -m 0644 deploy/systemd/newbiestocks-market-sync-health.service /etc/systemd/system/
sudo install -m 0644 deploy/systemd/newbiestocks-market-sync-health.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now newbiestocks-market-sync.timer newbiestocks-market-sync-health.timer
systemctl list-timers newbiestocks-market-sync.timer newbiestocks-market-sync-health.timer
journalctl -u newbiestocks-market-sync.service
```

Do not enable the timer until the prerequisites above are satisfied. GitHub CI
must never run this job against production databases.

## Scheduling

The configured scheduler polls every five minutes. The editable schedule time
and IANA timezone are read from `system_market_sync_config`; a database-backed
last-run date prevents more than one scheduled attempt per local calendar day.
The systemd host lock and PostgreSQL advisory lock prevent overlapping runs.
The database-backed issuer universe removes the need to pass a CSV/XLSX file
to every scheduled run. Do not schedule it in GitHub Actions against production.

## Remaining external dependency

The official BEI EOD workbook ingestion remains operator-driven until an
authorized, documented automated BEI feed or download integration is
available. Do not scrape the IDX website or treat API.co.id/Yahoo as a
replacement for BEI EOD. The BEI EOD table remains read-only to these OHLCV
provider sync commands.


## Editable runtime configuration

Global runtime options are stored in `system_market_sync_config` and are
managed from the Super Admin page **Pengaturan Sinkronisasi Pasar** through
`GET/PUT /api/v1/admin/market-sync-config`. Changes are validated, permission
checked, and recorded in `system_market_sync_config_audit`.

The systemd timer only polls every five minutes. The scheduler reads the
configured execution time and IANA timezone from PostgreSQL, then starts at
most one attempt per local calendar date. It reads provider choice, explicit
provider opt-in, symbol cap, expected universe count, pages, retries, retry
delay, per-symbol timeout, and inter-symbol pause from the same record. The
report-health timer polls every 30 minutes; health enablement and stale age are
also read from the database.

Defaults are deliberately safe: scheduled sync disabled, API.co.id disabled,
Yahoo disabled, Asia/Jakarta timezone, 18:30 schedule, one page, two retries,
15-minute per-symbol timeout, and a 25-hour report freshness threshold. Provider
API keys remain host secrets in `/etc/newbiestocks/market-sync.env`; they are
never returned by the settings API. After changing schedule or batch settings,
no code edit, frontend rebuild, or systemd daemon reload is needed.
