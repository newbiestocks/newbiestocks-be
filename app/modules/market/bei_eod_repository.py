"""Read-only queries for the separately stored public BEI EOD summary."""
from sqlalchemy import text
from app.db.connection import get_engine


def list_summaries(symbol=None, start=None, end=None, limit=100, offset=0):
    query = text("""
        SELECT symbol, market_date, high_price, low_price, close_price,
               change_value, volume, transaction_value, frequency,
               source, source_url, fetched_at
        FROM bei_eod_summary
        WHERE (CAST(:symbol AS text) IS NULL OR symbol=:symbol)
          AND (CAST(:start AS date) IS NULL OR market_date >= :start)
          AND (CAST(:end AS date) IS NULL OR market_date <= :end)
        ORDER BY market_date DESC, symbol
        LIMIT :limit OFFSET :offset
    """)
    with get_engine().connect() as connection:
        rows = connection.execute(query, {
            "symbol": symbol, "start": start, "end": end,
            "limit": limit, "offset": offset,
        }).mappings().all()
    result = []
    for row in rows:
        item = dict(row)
        for key in ("high_price", "low_price", "close_price", "change_value", "volume", "transaction_value"):
            if item[key] is not None:
                item[key] = str(item[key])
        result.append(item)
    return result
