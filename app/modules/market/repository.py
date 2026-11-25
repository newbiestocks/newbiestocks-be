"""Pembacaan data historis yang telah diimpor."""
from sqlalchemy import text
from app.db.connection import get_engine

def latest(limit, offset):
    # Satu observasi terbaru per simbol dan sumber; harga tetap berasal dari database.
    with get_engine().connect() as connection:
        rows = connection.execute(text("""SELECT symbol, market_date, close_price, source, source_timestamp, fetched_at, data_status FROM (SELECT *, row_number() OVER (PARTITION BY symbol, source ORDER BY market_date DESC, id DESC) AS rn FROM market_close) latest WHERE rn=1 ORDER BY symbol, source LIMIT :limit OFFSET :offset"""), {"limit": limit, "offset": offset}).mappings().all()
        return [{**dict(row), "close_price": str(row["close_price"])} for row in rows]  # Decimal dikirim sebagai string agar presisi tidak hilang.


def symbols(limit, offset):
    with get_engine().connect() as connection:
        rows = connection.execute(text("SELECT DISTINCT symbol FROM market_close ORDER BY symbol LIMIT :limit OFFSET :offset"), {"limit": limit, "offset": offset}).scalars().all()
        return list(rows)

def history(symbol, start, end, source, limit, offset):
    # Semua filter diikat sebagai parameter; tidak ada SQL dari teks pengguna.
    with get_engine().connect() as connection:
        rows = connection.execute(text("SELECT symbol, market_date, close_price, source, source_timestamp, fetched_at, data_status FROM market_close WHERE symbol=:symbol AND (CAST(:start AS date) IS NULL OR market_date >= :start) AND (CAST(:end AS date) IS NULL OR market_date <= :end) AND (CAST(:source AS text) IS NULL OR source = :source) ORDER BY market_date DESC, source, id DESC LIMIT :limit OFFSET :offset"), {"symbol": symbol, "start": start, "end": end, "source": source, "limit": limit, "offset": offset}).mappings().all()
        return [{**dict(row), 'close_price': str(row['close_price'])} for row in rows]


def recent_closes(symbol, source, limit=250):
    # Hanya satu sumber per perhitungan, tanpa mencampur observasi provider.
    with get_engine().connect() as connection:
        rows = connection.execute(text("SELECT market_date, close_price, source_timestamp, fetched_at FROM market_close WHERE symbol=:symbol AND source=:source ORDER BY market_date DESC LIMIT :limit"), {"symbol": symbol, "source": source, "limit": limit}).mappings().all()
        return [dict(row) for row in rows]


def screener_rows(source, after, limit=25):
    """Batasi satu batch ke 25 simbol dan 250 observasi per simbol."""
    from sqlalchemy import bindparam
    with get_engine().connect() as connection:
        symbols = list(connection.execute(text("SELECT DISTINCT symbol FROM market_close WHERE source=:source AND symbol > :after ORDER BY symbol LIMIT :limit"), {'source':source,'after':after,'limit':limit + 1}).scalars().all())
        more = len(symbols) > limit
        selected = symbols[:limit]
        if not selected: return [], False
        query = text("""SELECT symbol,market_date,close_price,source_timestamp,fetched_at FROM (SELECT symbol,market_date,close_price,source_timestamp,fetched_at,row_number() OVER (PARTITION BY symbol ORDER BY market_date DESC) AS rn FROM market_close WHERE source=:source AND symbol IN :symbols) x WHERE rn <= 250 ORDER BY symbol,market_date DESC""").bindparams(bindparam('symbols', expanding=True))
        rows = connection.execute(query, {'source':source,'symbols':selected}).mappings().all()
        groups = {symbol:[] for symbol in selected}
        for row in rows:
            groups[row['symbol']].append(dict(row))
        return [(symbol,groups[symbol]) for symbol in selected], more


def fundamentals(symbol, source, as_of, limit, offset):
    # Versi terbaru yang memang telah tersedia dan diimpor pada waktu as_of.
    with get_engine().connect() as connection:
        rows = connection.execute(text("""SELECT symbol,fiscal_period,metric,value,unit,source,source_url,available_at,fetched_at FROM (SELECT *,row_number() OVER (PARTITION BY symbol,fiscal_period,metric,source ORDER BY available_at DESC,fetched_at DESC,id DESC) AS rn FROM stock_fundamental WHERE symbol=:symbol AND available_at <= :as_of AND fetched_at <= :as_of AND (CAST(:source AS text) IS NULL OR source=:source)) x WHERE rn=1 ORDER BY fiscal_period DESC,metric,source LIMIT :limit OFFSET :offset"""), {'symbol':symbol,'source':source,'as_of':as_of,'limit':limit,'offset':offset}).mappings().all()
        return [{**dict(row),'value':str(row['value'])} for row in rows]
