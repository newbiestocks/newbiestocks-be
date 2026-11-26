# Market Intelligence — free-source implementation

## Product configuration

- Universe: `all` — every active IDX-listed common stock that can be identified from the official issuer universe. The collector must not silently narrow this to liquid stocks.
- Signal character: `balanced`.
- Publication: `night` (Asia/Jakarta), after the exchange session, source reconciliation, and data-quality checks.
- Output may be `BUY`, `HOLD`, `SELL`, or `NO SIGNAL`. Missing/stale/conflicting inputs must result in `NO SIGNAL`, never a fabricated quote or forced BUY.

## Free-source tiers

| Data | Primary | Secondary / supporting | Notes |
|---|---|---|---|
| Daily OHLCV | Yahoo Finance via existing `yfinance` adapter | Existing Api.co.id adapter only when a free allowance/key is available | Yahoo is an unofficial source; no SLA and coverage can vary. |
| Issuer universe and disclosures | Public IDX issuer directory, announcements and reports | Issuer investor-relations sites | Use the official downloadable/public list as the universe input. Respect IDX and issuer website terms and rate limits. |
| News | Existing GDELT DOC collector | Public publisher RSS/Atom feeds via `scripts.news.sync_rss` | Store headline, publisher, URL and timestamp only; do not republish article bodies without permission. |
| Macro / regulation | Bank Indonesia and OJK public publications | Official government releases | Public pages/documents, not assumed stable APIs. |

No paid provider is required by this design. Free does not mean unrestricted redistribution or commercial reuse; verify each provider's terms before exposing data publicly.

## All-universe daily OHLCV

The repository already contains `app.modules.market.providers.yahoo_finance` and `scripts.market.sync_market`. Use the new batch runner with a CSV downloaded from the official IDX issuer universe:

```powershell
.\.venv\Scripts\python.exe -m scripts.market.sync_free_universe .\data\idx_issuer_universe.csv --dry-run
.\.venv\Scripts\python.exe -m scripts.market.sync_free_universe .\data\idx_issuer_universe.csv
```

The CSV must contain one of these headers: `symbol`, `ticker`, `kode_emiten`, `kode_saham`, or `kode`. The runner deduplicates symbols, adds the Yahoo `.JK` suffix through the existing adapter, processes sequentially with a 1.5-second default pause, refreshes a seven-day overlap from the last stored session after the initial one-year history, and reports failed tickers. It never fabricates a missing universe or falls back to a paid endpoint. The actual universe completeness depends on the official input file and Yahoo ticker coverage.

To check a small subset before a full run, use `--limit 10`. This is an operator-controlled smoke run, not a claim that all IDX stocks were collected.

## News RSS ingestion

```powershell
.\.venv\Scripts\python.exe -m scripts.news.sync_rss --feed "https://publisher.example/rss"
```

Replace the example with a real HTTPS RSS/Atom URL whose publisher permits feed retrieval and the intended use. Repeat `--feed` for additional feeds. Google News RSS may be useful for personal discovery, but is not assumed to grant redistribution or commercial rights. GDELT remains available through the existing `scripts.news.sync_news` command.

## Night publication policy

1. Wait for the IDX session to finish and allow official closing data to become available.
2. Sync the issuer universe and daily OHLCV from Yahoo Finance.
3. Sync official issuer disclosures and public macro/regulatory information where available.
4. Sync GDELT and permitted publisher feeds.
5. Reconcile data by symbol/date/source; preserve provenance and timestamps.
6. Mark stale, missing, outlier, and cross-source conflict states.
7. Generate balanced analysis only for symbols meeting minimum data-quality and history requirements.
8. Publish after validation. If required inputs are incomplete, publish `NO SIGNAL` with the reason.

The technical Signal Engine now publishes a conservative `BUY`, `HOLD`, `SELL`, or `NO SIGNAL` decision per imported active symbol and provider. It requires at least 50 observations, fresh data (maximum five calendar days), and SMA20/SMA50/RSI/MACD/volume confirmation. Same-session provider closes differing by more than 2% are blocked as `NO SIGNAL`; prices are never averaged. The score is a transparent technical heuristic, not a trained model. Existing point-in-time fundamental scores are used as a small optional confirmation when available; conflicting fundamental sources more than 25 points apart result in `NO SIGNAL`. Article sentiment, macro regime, liquidity, corporate actions, and an authoritative exchange calendar are not yet integrated into the signal score. These remain explicit caveats, not assumed inputs. The target trading date remains null until a verified IDX trading calendar is integrated.

## Nightly pipeline and API

Apply migrations before the first run, then start the orchestrator. It imports the complete official universe, synchronizes Yahoo OHLCV, runs GDELT and any explicitly configured RSS feeds, and publishes signals last. A partial provider failure is reported and does not invent missing data; missing symbols are still published as `NO SIGNAL`.

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.market.run_market_intelligence_nightly --universe-csv .\data\idx_issuer_universe.csv --source-url "https://www.idx.co.id/"
```

With `--schedule`, the worker starts the all-universe OHLCV/news collection at 17:00 WIB by default, then publishes the signal snapshot at the 20:45 WIB target. Override the collection window with `--collection-hour` / `--collection-minute`, and the publication target with `--hour` / `--minute`. If the full universe collection runs past 20:45, publication runs immediately after collection completes; the scheduler does not publish early using a partially completed collector. RSS feeds can be supplied with repeated `--feed "https://publisher.example/rss"` arguments. Keep this process under a service manager and monitor its logs; a long-running all-universe sync can exceed the target window. The read-only API is `GET /api/v1/market-intelligence/signals` and `GET /api/v1/market-intelligence/signals/{symbol}`; both require the existing `market.view` permission.

## Operational constraints

- Existing `yfinance` dependency is already in `requirements.txt`; no API key is required for Yahoo.
- The Api.co.id client requires an API key and is optional; do not configure or rely on it for the free-only baseline.
- Existing GDELT collector stores headline metadata and links, not full article content.
- Migration `026_market_intelligence` is required for the issuer universe and signal history; apply it before importing the CSV or publishing signals.
- Run collectors as scheduled jobs, not inside HTTP request handlers. Start with a small ticker subset, inspect source coverage, then expand to the full official universe.
