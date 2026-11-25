# Final Migration Runbook

## Status

- Migration chain source metadata has been reviewed from revision 001 through 026.
- The chain is linear: `001_identity` is the root; each later revision points to the immediately preceding revision; `026_market_intelligence` is the current head on `main`.
- No migration was executed during this work.
- This review is a source-level dependency audit, not a successful Alembic/PostgreSQL runtime validation.
- Run the upgrade only from the integrated `main` branch containing the application code and migration revisions 001–026; do not apply this runbook to a partial feature branch.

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
| 025 | `025_issuer_classification` | Evidence-backed IDX-IC issuer classification and review permission |\n| 026 | `026_market_intelligence` | Active IDX issuer universe and daily market signal history |

Revisions 024–025 add portfolio dividend ledger support and evidence-backed issuer classification. Revision 026 adds the issuer universe and persisted Market Intelligence signal history.

## Before upgrading

1. Confirm deployment uses the integrated backend `main` branch and contains the application code corresponding to migration head `026_market_intelligence`.
2. Confirm the backend `.env` points to the intended development database `newbie_stocks`, not the default `postgres` database.
3. Stop API workers and background workers that may write to the database.
4. Take a PostgreSQL backup and verify the backup file is non-empty.
5. Confirm the active database and Alembic state.

Example PowerShell commands from `D:\Diki\Project\IDXStock\newbiestocks-be`:

```powershell
# Inspect the configured Alembic state
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic heads
.\.venv\Scripts\python.exe -m alembic history --verbose

# Inspect the database identity using psql if available
psql -h localhost -p 5432 -U newbiestock_dev -d newbie_stocks -c "SELECT current_database(), current_user;"
```

If the database is not at a known revision, or its schema was modified manually, stop and reconcile before upgrading. Do not use `alembic stamp` to bypass missing migrations.

## Backup and upgrade

Example backup (adapt the host/user flags to the local PostgreSQL installation):

```powershell
pg_dump --host localhost --port 5432 --username newbiestock_dev --dbname newbie_stocks --format=custom --no-owner --file .\backup-newbie-stocks-before-upgrade.dump
```

After verifying the backup and confirming that the intended branch contains revisions 001–025:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
```

The expected current revision is `026_market_intelligence` for the current `main` feature set.

## Post-upgrade checks

Use DBeaver or psql to confirm:

- `alembic_version` records `026_market_intelligence`.\n- `idx_issuer_universe` exists and contains only symbols imported from the explicitly supplied official-universe CSV.\n- `market_signal` exists and stores per-symbol, per-date, per-source signal snapshots.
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
- 025 refuses when issuer classification evidence exists.\n- 026 removes the universe and signal history tables; back up and confirm retention requirements before any downgrade.

Do not drop these tables or use downgrade as a routine rollback after production data has been collected. Prepare a forward-fix migration and backup/restore plan instead.

## Not performed

No local database access, migration execution, tests, lint, build, training, or backtest runtime was performed in this development sequence. The revision chain was reviewed from source only; PostgreSQL/Alembic runtime validation remains required. Run the upgrade only after the integrated backend PR is merged, the target database identity is confirmed, and a verified backup is available.
