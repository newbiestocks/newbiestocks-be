# Nightly provider batch runner

## Purpose

`scripts.market.run_provider_batch` runs incremental OHLCV sync one ticker at a
time. By default it reads the already-imported active issuer universe from
`idx_issuer_universe` in PostgreSQL, so a nightly run does not require an
operator to provide a CSV/XLSX file each time. An optional current official
CSV/XLSX file can override the database universe for a controlled import run.

The runner isolates provider failures: a failed ticker is retried and recorded,
then the runner continues with the next ticker. A JSON report records the
universe used, every ticker, attempt, exit code, timeout and sanitized
diagnostic metadata. Raw subprocess stdout/stderr are withheld, because
provider output can contain credentials even when they are not labelled.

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
- API.co.id is not enabled implicitly. An operator must pass
  `--enable-api-co-id` for each run after checking provider credentials,
  current quota, and terms.
- Yahoo requires `--allow-unofficial-yahoo` and is intended only for personal
  research; review the provider's terms before use.
- Each ticker is invoked separately. The runner does not bypass the existing
  API.co.id quota meter or pagination checkpoint.
- A non-zero exit is returned if any ticker remains failed after retries.
- The runner takes a PostgreSQL session advisory lock before invoking any
  provider, so another instance using the same database fails closed. The
  systemd `flock` additionally protects against overlapping runs on one host.
  Direct use of other scripts is not covered by the batch runner's lock.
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
contains failed/inconsistent ticker results. The health unit takes the same
nonblocking host lock as the batch and also checks the PostgreSQL batch lock.
If either is held, it exits successfully without examining an old report; this
means **check deferred**, not healthy or fresh. A failed systemd health unit is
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
4. Confirm the host timezone is `Asia/Jakarta`; the timer is scheduled for
   18:30 local time. The timer is persistent and may catch up after downtime.
5. Create the report directory writable by the service account and ensure the
   lock path is writable. `flock -n` prevents overlapping runs on this host.
6. First run the five-symbol command manually and inspect the JSON report.
   Only then install and enable the timers. After deployment, inspect failures
and review logs:

```bash
systemctl status newbiestocks-market-sync.service newbiestocks-market-sync-health.service
journalctl -u newbiestocks-market-sync.service -u newbiestocks-market-sync-health.service
```

A health-check failure should be investigated before treating the nightly data
as current.

The batch unit can run until its six-hour timeout, while the health timer runs
at 22:00, only 3.5 hours after its nominal 18:30 start. A deferred health check
will not itself retry after the batch ends. Monitor the batch unit's exit state
and rerun the read-only report checker after completion; do not treat a zero
exit caused by lock contention as evidence that the data is current. A timeout
or crash may leave the previous complete report in place: inspect its timestamp
and the service failure before rerunning. With 900 seconds per attempt and two
retries, one symbol can consume 45 minutes plus retry delays. The six-hour
limit therefore cannot guarantee completion even for five symbols. Per-symbol
pagination checkpoints can resume compatible requests; there is no global
batch checkpoint. A controlled rerun uses the same lock and may revisit symbols;
check provider permission, terms, quota and report before rerunning. Never
enable a timer solely because this template passed a static test.

On timeout or restart, first confirm the service has stopped and the database
session lock has been released. Review the previous report's timestamp and the
service journal, then, after authorization and quota review, rerun a bounded
sample. The final report is replaced only after all selected symbols finish;
an interrupted run does not create a partial final report. Missing a recent
report is not evidence of successful collection. The health check's deferred
exit has the same status as success in systemd, so operators must inspect the
batch unit separately; the static template has not been tested on a live host.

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

Run the batch runner after the market session. The database-backed universe
removes the need to pass an issuer file to every scheduled run. Ensure only one
batch run is active at a time; the supplied systemd template uses a non-blocking
host lock. Do not schedule it in GitHub Actions against production databases.

## Remaining external dependency

The official BEI EOD workbook ingestion remains operator-driven until an
authorized, documented automated BEI feed or download integration is
available. Do not scrape the IDX website or treat API.co.id/Yahoo as a
replacement for BEI EOD. The BEI EOD table remains read-only to these OHLCV
provider sync commands.


## External runtime configuration

Provider batch values are not embedded in the systemd command. Copy
`deploy/systemd/market-sync.env.example` to
`/etc/newbiestocks/market-sync.env`, then edit that host-only file. It controls
the provider source, explicit provider opt-in flag, page limit, retry count,
retry delay, per-symbol timeout, pause between symbols, sample/full-universe
limit, report path, and health-report freshness threshold. Protect the real file
with owner `newbiestocks:newbiestocks` and mode `0600`; never commit it.
The example defaults to a five-symbol sample and leaves API.co.id opt-in empty.
Only after credentials, quota, terms, and the active universe have been checked,
set `MARKET_SYNC_PROVIDER_FLAGS=--enable-api-co-id` and
`MARKET_SYNC_MAX_SYMBOLS=0` for a full-universe run. Set an
`MARKET_SYNC_EXPECTED_SYMBOL_COUNT` guard through a controlled service
override/command change only after confirming the live database count.

The timer's wall-clock schedule is intentionally managed by systemd rather than
application code. Change it without editing Python or the tracked unit by
creating a drop-in:

```bash
sudo systemctl edit newbiestocks-market-sync.timer
```

For example, to change the provider sync to 19:00 WIB:

```ini
[Timer]
OnCalendar=
OnCalendar=*-*-* 19:00:00
```

For the health timer, use
`sudo systemctl edit newbiestocks-market-sync-health.timer` and override
`OnCalendar` in the same way. After changes run
`sudo systemctl daemon-reload`, then
`sudo systemctl restart newbiestocks-market-sync.timer newbiestocks-market-sync-health.timer`.
Check the effective schedule with `systemctl list-timers`. The host timezone
must remain `Asia/Jakarta`.
