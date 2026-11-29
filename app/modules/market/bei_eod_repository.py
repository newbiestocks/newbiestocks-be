"""Read-only queries for the separately stored public BEI EOD summary."""
from sqlalchemy import text
from datetime import datetime, timezone
from app.db.connection import get_engine
from .bei_queries import read_history, read_dates


def insert_import_rows(rows, source_url):
    """Insert new shared observations without overwriting existing records."""
    query = text("""INSERT INTO bei_eod_summary
        (symbol,market_date,open_price,high_price,low_price,close_price,change_value,
         volume,transaction_value,frequency,source,source_url,fetched_at)
        VALUES (:symbol,:market_date,:open_price,:high_price,:low_price,:close_price,:change_value,
         :volume,:transaction_value,:frequency,'bei.public.eod',:source_url,:fetched_at)
        ON CONFLICT (symbol,market_date,source) DO NOTHING""")
    fetched_at = datetime.now(timezone.utc)
    inserted = 0
    with get_engine().begin() as connection:
        for row in rows:
            inserted += connection.execute(query, {**row, 'source_url': source_url, 'fetched_at': fetched_at}).rowcount
    return inserted


def list_dates(limit=500, offset=0):
    return read_dates(limit, offset)


def list_summaries(symbol=None, start=None, end=None, limit=100, offset=0):
    rows = read_history(symbol=symbol, start=start, end=end, limit=limit, offset=offset)
    result = []
    for row in rows:
        item = dict(row)
        for key in ("open_price", "high_price", "low_price", "close_price", "change_value", "volume", "transaction_value"):
            if item[key] is not None:
                item[key] = str(item[key])
        result.append(item)
    return result
