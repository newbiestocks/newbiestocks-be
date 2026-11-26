# BEI public EOD summary

## Scope
This dataset stores the public IDX daily stock summary as a distinct data product. It is not an intraday feed and is not a complete OHLCV bar: the public summary does not guarantee an Open value or transaction-by-transaction sequence.

## Source and ingestion
- Source page: https://www.idx.co.id/id/data-pasar/ringkasan-perdagangan/ringkasan-saham
- Ingest only files explicitly downloaded/exported from the official IDX page by an operator.
- Do not scrape/crawl the IDX website or bypass access controls.
- Preserve the original file and record the source URL and fetch timestamp with each imported batch.
- Validate and normalize all rows before writing; use idempotent upserts by symbol/date/source.

## Data contract
Available fields are stored independently: high, low, close, change value, volume, transaction value, and frequency. Fields absent from the source file remain NULL. Never infer Open, intraday ticks, candle sequences, or price timestamps from EOD summary data.

## Product rules
- BEI remains the primary source. API.co.id and Yahoo Finance are reference-only and must not overwrite this table.
- EOD summary rows must not be inserted into `market_close` or used to calculate OHLC technical indicators.
- Dashboard must label this data `BEI EOD` and show market date and fetched_at/freshness.
- Existing recap schedules and calculations are out of scope and must remain unchanged.
- Do not describe this dataset as realtime or 15-minute delayed.

## Operator workflow

1. Download the official BEI ringkasan saham file manually and keep the original file unchanged for audit.
2. Validate the file first; this command must not write to PostgreSQL:

```bash
python -m scripts.market.import_bei_eod_summary "data/import/Ringkasan Saham-YYYYMMDD.xlsx" --dry-run
```

3. Review the valid/rejected row counts and sample rejected-row reasons. Do not proceed if the workbook headers or market date are not recognized.
4. Apply database migrations from the backend repository root:

```bash
alembic upgrade head
```

5. Import only after a successful dry-run and migration:

```bash
python -m scripts.market.import_bei_eod_summary "data/import/Ringkasan Saham-YYYYMMDD.xlsx"
```

If the workbook has no trade-date column, pass the date explicitly with `--date YYYY-MM-DD`. The importer accepts CSV, XLSX, and XLSM; CSV delimiters comma, semicolon, tab, and pipe are detected. It requires a close price for traded rows, validates high/low/close consistency, and only accepts source URLs on the official `idx.co.id` domain. For rows with zero volume, transaction value, and frequency, zero high/low values are treated as BEI no-trade sentinels and stored as NULL; a reported close of zero in that same no-trade case is stored as NULL. Reported nonzero close values are preserved.

Never run the write import against production until the operator has reviewed the source file and dry-run output. The migration and import are intentionally separate operations.
