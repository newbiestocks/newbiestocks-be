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

The CSV must contain one of these headers: `symbol`, `ticker`, `kode_emiten`, `kode_saham`, or `kode`. The runner deduplicates symbols, adds the Yahoo `.JK` suffix through the existing adapter, processes sequentially, and reports failed tickers. It never fabricates a missing universe or falls back to a paid endpoint. The actual universe completeness depends on the official input file and Yahoo ticker coverage.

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

The existing technical indicator and fundamental scoring modules are inputs, not a complete Market Intelligence signal engine. This source integration does not yet implement or schedule automated BUY/HOLD/SELL publication. Do not claim nightly signals are live until that engine, an official universe refresh, and a scheduler are implemented and operationally verified.

## Operational constraints

- Existing `yfinance` dependency is already in `requirements.txt`; no API key is required for Yahoo.
- The Api.co.id client requires an API key and is optional; do not configure or rely on it for the free-only baseline.
- Existing GDELT collector stores headline metadata and links, not full article content.
- Do not run database migrations for these collector additions; they reuse existing `market_close`, `provider_sync`, and `news_article` tables.
- Run collectors as scheduled jobs, not inside HTTP request handlers. Start with a small ticker subset, inspect source coverage, then expand to the full official universe.
