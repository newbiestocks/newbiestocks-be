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
