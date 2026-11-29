# Market Intelligence — free-source implementation

## Product configuration

- Universe: `all` — every active IDX-listed common stock that can be identified from the official issuer universe. The collector must not silently narrow this to liquid stocks.
- Signal character: `balanced`.
- Publication: `night` (Asia/Jakarta), after the exchange session, source reconciliation, and data-quality checks.
- Output may be `BUY`, `HOLD`, `SELL`, or `NO SIGNAL`. Missing/stale/conflicting inputs must result in `NO SIGNAL`, never a fabricated quote or forced BUY.

## Free-source tiers

| Data | Primary | Secondary / supporting | Notes |
|---|---|---|---|
| Daily OHLCV | Authorized manual imports or a provider whose terms explicitly permit the intended multi-user use | Api.co.id Daily endpoint (API key; Free tier has 500 hits/month) | Yahoo is unofficial and restricted to explicit personal/research opt-in; not the default multi-user ingestion source. Api.co.id Free quota is not enough for a full 944-symbol pass. |
| Issuer universe and disclosures | Public IDX issuer directory, announcements and reports | Issuer investor-relations sites | Use the official downloadable/public list as the universe input. Respect IDX and issuer website terms and rate limits. |
| News | Existing GDELT DOC collector | Public publisher RSS/Atom feeds via `scripts.news.sync_rss` | Store headline, publisher, URL and timestamp only; do not republish article bodies without permission. |
| Macro / regulation | Bank Indonesia and OJK public publications | Official government releases | Public pages/documents, not assumed stable APIs. |

No paid provider is required by this design. Free does not mean unrestricted redistribution or commercial reuse; verify each provider's terms before exposing data publicly.

## Official issuer-universe source

- Candidate master source: IDX **Daftar Saham** at `https://www.idx.co.id/id/data-pasar/data-saham/daftar-saham`. The page exposes code, company name, listing date, shares, and listing board, matching the optional columns supported by the importer.
- During the web review on 26 November 2026, the IDX page displayed 944 entries. This is a time-bound page count, not a committed/imported CSV and not a permanent expected count. Always download the current official file and reconcile its rows before importing.
- IDX separately describes its market-data and data-reference licensing, including redistributor contact for displaying stock-price data on a company website. A public page or downloadable issuer list must not be treated as a license to redistribute market prices.

## Provider candidate review — 26 November 2026

- DataCedar was reviewed as a possible additional IDX daily-history source. Its public IDX directory reports 839 symbol pages; the Explorer plan advertises one year of daily history and up to three symbols per request. This is not proof of full coverage against the official IDX universe, and symbol pages explicitly warn that availability varies.
- DataCedar's Terms permit querying/using data for internal research, analysis, model development, backtesting, and trading, but prohibit publishing or redistributing raw or substantially similar data and prohibit systematically mirroring a substantial part of its archive. Its plan also does not grant bulk/offline archive delivery rights by default.
- Decision: **do not integrate DataCedar as a NewbieStocks multi-user price feed** unless the provider gives written permission covering display/redistribution to application users and the intended storage/cache behavior. A free API key alone is not a redistribution license.
- References: [DataCedar IDX coverage](https://datacedar.com/markets/idx), [Explorer plan](https://datacedar.com/pricing), [Terms of Service — permitted/prohibited use](https://datacedar.com/terms). See also [IDX Data Services](https://www.idx.id/en/products/idx-data-services/) for IDX's distinction between Display and Non-Display licensing.

## All-universe daily OHLCV

The official IDX CSV establishes the issuer universe; it does not provide OHLCV prices. The repository contains a Yahoo Finance adapter for personal/research use only. Yahoo is unofficial, has no coverage/SLA guarantee, and its availability does not establish redistribution rights for a multi-user product. The batch runner therefore imports the universe without downloading prices by default:

```powershell
.\.venv\Scripts\python.exe -m scripts.market.sync_free_universe .\data\idx_issuer_universe.csv --dry-run
.\.venv\Scripts\python.exe -m scripts.market.sync_free_universe .\data\idx_issuer_universe.csv --universe-only
```

The CSV must contain one of these symbol headers: `symbol`, `ticker`, `kode_emiten`, `kode_saham`, or `kode`. It also reads optional issuer-name columns (`issuer_name`, `nama_emiten`, `nama perusahaan`), listing-board columns (`listing_board`, `papan_pencatatan`, `papan pencatatan`), listing-date columns (`listing_date`, `tanggal pencatatan`), and listed-share columns (`listed_shares`, `saham`, `jumlah saham`) when present. Migration `027_issuer_master_metadata` adds the nullable date/share-count fields. The runner deduplicates symbols and updates issuer name, listing board, source URL, and active status without erasing existing metadata when optional CSV fields are blank. It never fabricates a missing universe. The actual universe completeness depends on the date, scope, and quality of the official input file. This step does not claim that price history exists.

For personal research only, after reviewing Yahoo Finance terms and accepting the limitations, an operator may explicitly opt in to the unofficial price adapter with `--allow-unofficial-yahoo --limit 10`. The batch runner requires this explicit flag; without it, price collection is rejected. The flag does not grant redistribution or commercial rights and must not be enabled for a multi-user deployment without separate approval. A limited run is not evidence of full IDX coverage.

## Api.co.id daily OHLCV sync (quota-controlled operator run)

The direct Api.co.id adapter is available for a deliberately selected symbol subset. Store the API key in the backend `.env` as `DEVELOPMENT_IDX_API_KEY`; never put it in a command line, source file, or chat. For an existing symbol, use incremental mode so the start date is derived from the latest stored session and the last three calendar days are rechecked to capture provider corrections:

```powershell
.\\.venv\\Scripts\\python.exe -m scripts.market.sync_market BBCA BBRI --source api.co.id --incremental --max-pages 1
```

On a symbol with no stored history, incremental mode performs the provider's normal initial-history request. `--recheck-days 0` starts strictly after the latest stored date; values 1–30 re-fetch an overlap window and upsert corrected candles. If `--to` is earlier than the calculated start, the symbol is skipped without a provider request. The default remains the existing full/default provider range unless `--incremental` is explicitly supplied. `--max-pages` caps requests per symbol; each page is a separate provider hit. Opaque pagination cursors are persisted per provider/symbol in `market_sync_checkpoint` and resumed only when the saved request range, explicit `--from` mode, incremental mode, and `--recheck-days` still match. The cursor is committed in the same database transaction as the returned OHLCV rows. If a run stops before the page batch is committed, requests since the last checkpoint may be repeated and will consume additional hits. Migration `029_market_sync_checkpoint` is required. A local monthly reservation meter in `provider_api_usage` reserves one hit atomically before each page request and fails closed when the configured budget is exhausted or the meter is unavailable. The default local limit is 500/month and can be adjusted in the environment-specific `.env` setting, for example `DEVELOPMENT_API_CO_ID_MONTHLY_HIT_LIMIT=500` for development (`TEST_` or `PRODUCTION_` prefixes apply to those environments). The unprefixed `API_CO_ID_MONTHLY_HIT_LIMIT` is not read by the current settings loader. This meter does not include use of the same API key outside this application and is not the provider's billing counter. Migration `028_api_co_id_quota` is required. The Free quota is not sufficient for all 944 IDX symbols in one pass; keep the subset within the remaining monthly budget and confirm that the provider's terms permit the intended use.

## News RSS ingestion

```powershell
.\.venv\Scripts\python.exe -m scripts.news.sync_rss --feed "https://publisher.example/rss"
```

Replace the example with a real HTTPS RSS/Atom URL whose publisher permits feed retrieval and the intended use. Repeat `--feed` for additional feeds. Google News RSS may be useful for personal discovery, but is not assumed to grant redistribution or commercial rights. GDELT remains available through the existing `scripts.news.sync_news` command.

## Manual event-calendar import

The calendar API and UI read only events that an operator has imported; they do not claim to be an official IDX trading-session calendar or an automatically maintained macroeconomic calendar. Use only event data whose source permits the intended internal use. The importer validates the complete file before opening a database transaction, rejects malformed timestamps and non-HTTP(S) provenance URLs, deduplicates repeated events, and supports a no-write dry run.

Required CSV columns: `title,region,scheduled_at,importance,source,source_url`. `scheduled_at` must be ISO-8601 with an explicit timezone, for example `2026-12-03T10:00:00+07:00`; importance is `low`, `medium`, or `high`.

```powershell
.\.venv\Scripts\python.exe scripts/importers/import_calendar.py .\data\calendar_events.csv --dry-run
.\.venv\Scripts\python.exe scripts/importers/import_calendar.py .\data\calendar_events.csv
```

The importer writes all validated events in one transaction and skips existing events using the database uniqueness key. A successful import does not verify that an event is official, complete, or still current; operators must check the source URL and update/correct events when publishers change schedules. Do not use this event feed as an exchange-session calendar until an authoritative IDX calendar dataset and its update process are separately verified.

## Night publication policy

Market Intelligence also reads the separately stored `bei.public.eod` summaries for signal publication and price coverage. On an equal latest market date, BEI takes precedence over Api.co.id and Yahoo. It never mixes their observations, and keeps cross-source conflict checks. BEI has no source publication timestamp: only its recorded import time (`fetched_at`) establishes availability, so a late import cannot be used for a prior cutoff. At least 50 valid closing observations are still required; missing closes are rejected rather than filled. Existing signals are updated only on scheduled or explicit publication. The market-regime panel and ATR trading plan do not yet consume BEI summaries.

1. Wait for the IDX session to finish and allow official closing data to become available.
2. Import the official issuer universe. Price collection is skipped unless an operator explicitly enables the unofficial Yahoo research-only opt-in or configures another authorized source.
3. Official issuer disclosures and public macro/regulatory sources are not yet automatically ingested by this pipeline; use authorized manual imports until a permitted adapter is implemented.
4. Sync GDELT and permitted publisher feeds.
5. Reconcile data by symbol/date/source; preserve provenance and timestamps.
6. Mark stale, missing, outlier, and cross-source conflict states.
7. Generate balanced analysis only for symbols meeting minimum data-quality and history requirements.
8. Publish after validation. If required inputs are incomplete, publish `NO SIGNAL` with the reason.

The technical Signal Engine publishes at most one selected-source `BUY`, `HOLD`, `SELL`, or `NO SIGNAL` decision per active issuer for a signal date. It selects the source with the freshest stored market date (preferring BEI EOD on a tie, then Api.co.id, Yahoo, and other sources); it does not count the same issuer once per provider. It requires at least 50 observations, fresh data (maximum five calendar days), and SMA20/SMA50/RSI/MACD/volume confirmation. Price rows are bounded by market date, provider source timestamp, and application fetched-at time at the WIB end-of-signal-date cutoff; optional fundamental observations use the same cutoff. Same-session provider closes differing by more than 2% are blocked as `NO SIGNAL`; prices are never averaged. The 0–100 score is a transparent technical heuristic, not a trained model or a probability. The engine does not publish numeric confidence until a model is calibrated and evaluated out of sample. Existing point-in-time fundamental scores are used as a small optional confirmation when available; conflicting fundamental sources more than 25 points apart result in `NO SIGNAL`. Recent relevant news headlines contribute a 10% deterministic keyword-sentiment component when available; missing news is not imputed and leaves the base technical/fundamental score unchanged. This is headline-only heuristic analysis, not article-body understanding, fact verification, ML, or causal event analysis. Macro/regulatory regime, liquidity, corporate actions, and an authoritative exchange calendar are not yet integrated into the signal score. These remain explicit caveats, not assumed inputs. The target trading date remains null until a verified IDX trading calendar is integrated.

## Nightly pipeline and API

Apply migrations before the first run, then start the orchestrator. It imports the official issuer universe, runs GDELT and explicitly configured RSS feeds, and publishes signals last. It does not download Yahoo OHLCV by default. Existing price observations from authorized imports/providers are used; symbols without eligible observations are published as `NO SIGNAL`. Yahoo collection can only be enabled with the explicit `--allow-unofficial-yahoo` personal/research opt-in and is not approved for multi-user redistribution.

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.market.run_market_intelligence_nightly --universe-csv .\data\idx_issuer_universe.csv --source-url "https://www.idx.co.id/id/data-pasar/data-saham/daftar-saham"
```

For a small, explicitly budgeted Api.co.id subset, repeat `--api-symbol` in the orchestrator command; the collector uses incremental mode and one page per symbol by default. Example: `--api-symbol BBCA --api-symbol BBRI`. Use `--api-max-pages` only when the remaining quota supports the extra page requests. This does not imply full-universe price coverage; each symbol/page consumes a separate provider hit.

With `--schedule`, the worker imports the issuer universe and collects configured news at 17:00 WIB by default, then publishes the signal snapshot at the 20:45 WIB target. Add `--schedule` to the orchestrator command when a long-running daily process is intended. It skips Yahoo price collection unless `--allow-unofficial-yahoo` is explicitly supplied for personal/research use. Override the collection window with `--collection-hour` / `--collection-minute`, and the publication target with `--hour` / `--minute`. If the full universe collection runs past 20:45, publication runs immediately after collection completes; the scheduler does not publish early using a partially completed collector. RSS feeds can be supplied with repeated `--feed "https://publisher.example/rss"` arguments. Keep this process under a service manager and monitor its logs; a long-running all-universe sync can exceed the target window. The read-only APIs include `GET /api/v1/market-intelligence/signals`, `GET /api/v1/market-intelligence/signals/{symbol}`, `GET /api/v1/market-intelligence/coverage`, `GET /api/v1/market-intelligence/market-regime`, and `GET /api/v1/market/provider-quota`; they require the corresponding existing market-view permission. Coverage reports active master-universe counts, stored/fresh/stale prices, processed symbols, and per-source latest dates. The quota endpoint reports local request reservations only, not official provider billing usage. The coverage count is only as complete as the imported official universe file.

## Windows Task Scheduler helper (source prepared, not installed)

For a local Windows development environment, the repository includes per-user task registration helpers. After a current IDX issuer CSV is downloaded and the backend virtual environment/database are ready, run PowerShell from the backend repository root:

```powershell
.\scripts\windows\register_market_intelligence_task.ps1 -UniverseCsv .\data\idx_issuer_universe.csv
# Optional: pass RSS/Atom feeds after checking publisher terms
.\scripts\windows\register_market_intelligence_task.ps1 -UniverseCsv .\data\idx_issuer_universe.csv -Feed @("https://publisher.example/rss")
```

To enable a small Api.co.id watch subset in the scheduled task, register it with `-ApiSymbol @("BBCA", "BBRI")`; `-ApiMaxPages 1` is the default and each requested page consumes quota. Keep the list within the provider's remaining monthly budget. Example:

```powershell
.\\scripts\\windows\\register_market_intelligence_task.ps1 -UniverseCsv .\\data\\idx_issuer_universe.csv -ApiSymbol @("BBCA", "BBRI") -ApiMaxPages 1
```

The task starts at Windows logon and keeps the Python scheduler running during that user session. It writes to `logs\market-intelligence-scheduler.log`, which is ignored by Git. Use `scripts\windows\unregister_market_intelligence_task.ps1` to stop and remove it. The helper has not been executed or validated on the user's machine. It does not enable Yahoo Finance; without an authorized price feed, missing symbols remain `NO SIGNAL`. A user-session task is not a production service and stops when that session ends.

## Operational constraints

- Existing `yfinance` dependency is already in `requirements.txt`; no API key is required for Yahoo, but the adapter is unofficial and restricted to personal/research opt-in. Both the batch importer and direct `sync_market.py` CLI require `--allow-unofficial-yahoo`; no redistribution rights are implied.
- The Api.co.id client requires a backend-only API key. Its Free-tier quota is insufficient for a full 944-symbol pass; use it only for an explicitly budgeted subset until a larger authorized quota and redistribution rights are confirmed. The application tracks local monthly request reservations atomically and displays them in Market Intelligence; it cannot see requests made by other applications using the same key.
- Existing GDELT collector stores headline metadata and links, not full article content.
- Migrations `026_market_intelligence` through `029_market_sync_checkpoint` are required for the issuer universe, signal history, issuer metadata, API quota reservations, and resumable pagination; apply them before importing the CSV, using the quota meter, resuming cursors, or publishing signals.
- Run collectors as scheduled jobs, not inside HTTP request handlers. Start with a small ticker subset, inspect source coverage, and expand only when the provider's quota, coverage, and rights support the intended universe.


## BEI-only page migration (2026-11-29; current UI behavior)

Market Intelligence now requests source=bei.public.eod for signals, coverage and market breadth. GET /api/v1/market-intelligence/signals and /coverage accept an optional source string (1-100 chars); omission preserves previous multi-source behavior. Filtering occurs before signal ranking/pagination and on both price-union branches in coverage. Existing provider records are retained. No provider ingestion/publishing defaults or signal formula were changed.

### Exact pagination totals (2026-11-29)

GET `/api/v1/market-intelligence/signals` accepts optional `include_total=true`.
Only opted-in responses add `meta.total`: count after source/date/ranking/signal
filters, before LIMIT/OFFSET. Empty or out-of-range pages still return the
filtered total. Data shape and default caller behavior remain compatible.
`app/modules/market/intelligence.py::_signals_query` supplies both list/count;
latest=true reads current results, while date archive queries retain legacy support.
Pagination itself introduces no publication, provider call or stored count.
Subsequent user-requested migration038 adds the formula configuration table;
list/count both use its market.signals SQL via app/db/formula.py. The temporary
Python _signals_query helper has been removed. See [FORMULA.md](FORMULA.md).

The page uses the latest imported BEI date initially, removes the Api.co.id quota widget and legacy ATR trading-plan form, and omits unsupported SMA/regime/confidence metrics. Empty results mean BEI signal publication has not produced rows for the selected date; importing prices does not itself publish signals. Breadth retains the existing five-calendar-day point-in-time cutoff and approved sector metadata; it is not a prediction of IHSG. No paid services, database migration or automatic publishing was introduced.


## Analysis date versus price date (2026-11-29)

The page defaults to today's analysis date in Asia/Jakarta, not the last imported trading date. signal_date identifies when the analysis is eligible to use known inputs; market_date identifies the price session used. Late-imported historical rows are allowed for current analysis only after fetched_at; historical cutoffs remain unchanged. Full history imported today does not make it available in an earlier snapshot. The publisher CLI defaults to bei.public.eod, and an explicit --source remains supported. Existing historical snapshots are retained; refreshing the page reloads persisted results rather than publishing or placing orders.


## Manual BEI calculation button (2026-11-29)

POST /api/v1/market-intelligence/publish is a new write endpoint requiring allowed Origin, authenticated session and role.manage, matching BEI import administration. It accepts no custom source/date and calls the existing publisher for today's Asia/Jakarta date and bei.public.eod only. Response data contains signal_date, source, total and counts. API publication uses a PostgreSQL advisory lock; concurrent API requests receive 409. The lock is always released. Existing read endpoints and CLI remain compatible.

In the page header, Hitung analisis BEI executes publication and then reloads the saved results automatically. Perbarui only reloads snapshots. The button is restricted to data administrators. Calculation may take minutes; do not configure a short proxy timeout for this synchronous endpoint. On a lost response, refresh saved results before retrying. No scheduler, provider request, migration or real trading is enabled by this action.


## Once-per-day publication (2026-11-29)

BEI publication now checks for existing results for the requested analysis date under a PostgreSQL advisory lock shared by API/CLI/scheduler entry points. Existing results cause HTTP 409; same-day overwrite is no longer allowed. Failed transactions leave no results and may retry. GET /market-intelligence/publication-status returns today's publication status with no-store caching and market.view authorization. The UI disables the publication button when today's result exists. Historical snapshot storage remains unchanged; no deletion/migration was performed.


## Current-result storage (2026-11-29; supersedes daily BEI snapshot growth)

Migration 036 creates market_signal_current with a unique symbol/source key and seeds the latest existing BEI results. Future BEI publication updates these rows in place; it does not append daily records to market_signal. Existing snapshots stay untouched as a fixed legacy archive, and BEI price history remains available for indicators. The once-per-day WIB advisory-lock guard/status now uses current storage; backdated current publication is rejected.

GET /market-intelligence/signals?source=bei.public.eod&latest=true reads current storage without requiring a daily signal_date. Omitted latest preserves legacy snapshot date queries by combining the archive and current rows. The page uses latest=true and shows the stored analysis date as information; coverage/breadth are as of today WIB. A new trading day can update the same records after the daily guard permits it. The migration downgrade preserves current values into the old schema before dropping the new table. No historical price/user data was removed.
