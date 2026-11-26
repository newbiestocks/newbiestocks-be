# Final Migration Runbook

## Status

- Migration chain source metadata has been reviewed from revision 001 through 029.
- The chain is linear: `001_identity` is the root; each later revision points to the immediately preceding revision. `026_market_intelligence` is the current head on `main`; feature branch `feat/market-data-coverage-trust` adds revisions 027–029, making 029 the expected head after integration. Revision 029 includes the incremental pagination overlap option.
- No migration was executed during this work.
- This review is a source-level dependency audit, not a successful Alembic/PostgreSQL runtime validation.
- Run the upgrade only from the integrated `main` branch containing the application code and migration revisions 001–029; do not apply this runbook to a partial feature branch.

## Revision order

| Order | Revision | Purpose |
|---:|---|---|
| 001 | `001_identity` | User identity and sessions |
| 002 | `002_rbac` | Roles and permissions |
| 003 | `003_favorites` | Personal watchlists |
| 004 | `004_market` | Historical market close |
| 005 | `005_portfolio` | Portfolio, positions, trades |
| 006 | `006_notifications` | Notifications |
| 007 | `007_risk` | Risk sizing |
| 008 | `008_cash` | Cash ledger (deposit/withdraw) |
| 009 | `009_paper` | Paper trading |
| 010 | `010_news` | News records |
| 011 | `011_admin` | Administration and audit |
| 012 | `012_backtest` | User backtest history and permission |
| 013 | `013_admin_status` | User status administration |
| 014 | `014_calendar` | Trading calendar |
| 015 | `015_fundamental` | Fundamental observations |
| 016 | `016_notification_settings` | Notification preferences |
| 017 | `017_model_registry` | Research model registry |
| 018 | `018_sessions` | Session management changes |
| 019 | `019_user_settings` | User settings |
| 020 | `020_portfolio_reversal` | Portfolio reversals and audit |
| 021 | `021_market_screener` | OHLCV and market indicator snapshots |
| 022 | `022_source_preferences` | Per-user data-source preferences |
| 023 | `023_xbrl_ingestion` | Raw XBRL document/fact storage |
| 024 | `024_portfolio_dividends` | Cash ledger supports DIVIDEND |
| 025 | `025_issuer_classification` | Evidence-backed IDX-IC issuer classification and review permission |
| 026 | `026_market_intelligence` | Active IDX issuer universe and daily market signal history |
| 027 | `027_issuer_master_metadata` | IDX issuer listing date and listed-share count metadata |
| 028 | `028_api_co_id_quota` | Persistent monthly Api.co.id request reservations and local quota enforcement |
| 029 | `029_market_sync_checkpoint` | Opaque pagination resume state per provider/symbol, including request range, explicit-start mode, and incremental recheck-days |

Revisions 024–025 add portfolio dividend ledger support and evidence-backed issuer classification. Revision 026 adds the issuer universe and persisted Market Intelligence signal history. Revision 027 adds optional listing date and listed-share count fields to the issuer master. Revision 028 adds the local API hit meter; it does not claim to report provider billing usage. Revision 029 stores pagination checkpoints and the options required to decide whether a saved cursor can safely be resumed.

## Before upgrading

1. Confirm deployment uses the integrated backend `main` branch and contains the application code corresponding to migration head `029_market_sync_checkpoint`.
2. Confirm the backend `.env` points to the intended development database `newbie_stocks`, not the default `postgres` database.
3. Stop API workers and background workers that may write to the database.
4. Take a PostgreSQL backup and verify the backup file is non-empty.
5. Confirm the active database and Alembic state.

Example PowerShell commands from `D:\Diki\Project\IDXStock
ewbiestocks-be`:

```powershell
# Inspect the configured Alembic state
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic heads
.\.venv\Scripts\python.exe -m alembic history --verbose

# Inspect the database identity using psql if available
psql -h localhost -p 5432 -U postgres -d newbie_stocks -c "SELECT current_database(), current_user;"
```

If the database is not at a known revision, or its schema was modified manually, stop and reconcile before upgrading. Do not use `alembic stamp` to bypass missing migrations.

## Backup and upgrade

Example backup (adapt the host/user flags to the local PostgreSQL installation):

```powershell
pg_dump --host localhost --port 5432 --username postgres --dbname newbie_stocks --format=custom --no-owner --file .\backup-newbie-stocks-before-upgrade.dump
```

After verifying the backup and confirming that the integrated branch contains revisions 001–029:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
```

The expected current revision after integrating the market-data coverage branch is `029_market_sync_checkpoint`.

## Post-upgrade checks

Use DBeaver or psql to confirm:

- `alembic_version` records `029_market_sync_checkpoint` after the branch is integrated.
- `idx_issuer_universe` exists and contains only symbols imported from the explicitly supplied official-universe CSV; `listing_date` and `listed_shares` are nullable and populated only when present in the CSV.
- `provider_api_usage` contains monthly local hit reservations for Api.co.id; `hit_count` must remain within `hit_limit`.
- `market_sync_checkpoint` stores only non-empty opaque cursors; `recheck_days` is null for non-incremental syncs or between 0 and 30 for incremental syncs.
- `market_signal` exists and stores per-symbol, per-date, per-source signal snapshots.
- `portfolio_cash_entry` accepts only DEPOSIT, WITHDRAW, or DIVIDEND.
- `issuer_classification` exists and is initially empty; no issuer/sector records are seeded.
- Permission `issuer.classification.manage` exists and is assigned to Super Admin.
- `xbrl_document` and `xbrl_fact` exist.
- `backtest_run` and `model_registry` exist.
- No data was inserted by the migration itself other than permission/role metadata.

## Downgrade warnings

Several revisions intentionally refuse destructive downgrade after data has been written:

- 020 refuses when reversal entries exist.
- 021 refuses when OHLCV or indicator snapshots exist.
- 023 refuses when XBRL documents/facts exist.
- 024 refuses when DIVIDEND entries exist.
- 025 refuses when issuer classification evidence exists.
- 026 removes the universe and signal history tables; back up and confirm retention requirements before any downgrade.
- 027 refuses to remove listing date/share-count columns once metadata has been stored.
- 028 refuses to drop the quota table once any request reservations have been recorded.
- 029 refuses to drop the checkpoint table while any pending pagination cursor remains.

Do not drop these tables or use downgrade as a routine rollback after production data has been collected. Prepare a forward-fix migration and backup/restore plan instead.

## Not performed

No local database access, migration execution, tests, lint, build, training, or backtest runtime was performed in this development sequence. The revision chain was reviewed from source only; PostgreSQL/Alembic runtime validation remains required. Migrations 027–029 are branch-only and must not be run until the related backend code is integrated. Run the upgrade only after the integrated backend PR is merged, the target database identity is confirmed, and a verified backup is available.
