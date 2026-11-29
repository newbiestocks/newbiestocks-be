"""Pembacaan data historis dan snapshot indikator tersimpan."""
from sqlalchemy import text
from app.db.connection import get_engine


def latest(limit, offset):
    with get_engine().connect() as connection:
        rows = connection.execute(text("""SELECT symbol, market_date, close_price, volume, source, source_timestamp, fetched_at, data_status FROM (SELECT *, row_number() OVER (PARTITION BY symbol, source ORDER BY market_date DESC, id DESC) AS rn FROM market_close WHERE symbol <> '^JKSE') latest WHERE rn=1 ORDER BY volume DESC NULLS LAST, symbol, source LIMIT :limit OFFSET :offset"""), {"limit": limit, "offset": offset}).mappings().all()
        return [{**dict(row), "close_price": str(row["close_price"])} for row in rows]


def symbols(limit, offset):
    with get_engine().connect() as connection:
        rows = connection.execute(text("SELECT DISTINCT symbol FROM market_close WHERE symbol <> '^JKSE' ORDER BY symbol LIMIT :limit OFFSET :offset"), {"limit": limit, "offset": offset}).scalars().all()
        return list(rows)


def issuers(limit, offset, query=None):
    """Search the imported active BEI issuer master, not provider price coverage."""
    with get_engine().connect() as connection:
        rows = connection.execute(text("""SELECT symbol, issuer_name, listing_board, source_url, imported_at
            FROM idx_issuer_universe
            WHERE is_active=TRUE AND (CAST(:query AS text) IS NULL
                OR strpos(symbol,:query)>0 OR strpos(upper(coalesce(issuer_name,'')),:query)>0)
            ORDER BY symbol LIMIT :limit OFFSET :offset"""),
            {'query': query, 'limit': limit, 'offset': offset}).mappings().all()
        return [dict(row) for row in rows]


def history(symbol, start, end, source, limit, offset):
    with get_engine().connect() as connection:
        rows = connection.execute(text("SELECT symbol, market_date, close_price, source, source_timestamp, fetched_at, data_status FROM market_close WHERE symbol=:symbol AND (CAST(:start AS date) IS NULL OR market_date >= :start) AND (CAST(:end AS date) IS NULL OR market_date <= :end) AND (CAST(:source AS text) IS NULL OR source = :source) ORDER BY market_date DESC, source, id DESC LIMIT :limit OFFSET :offset"), {"symbol": symbol, "start": start, "end": end, "source": source, "limit": limit, "offset": offset}).mappings().all()
        return [{**dict(row), "close_price": str(row["close_price"])} for row in rows]


def recent_bei_eod_closes(symbol, source, limit=250, as_of=None, available_by=None):
    """Use the same BEI history query as market pages; keep point-in-time availability."""
    from .bei_queries import read_history
    return read_history(symbol=symbol, source=source, end=as_of, available_by=available_by, limit=limit, projection='analysis')


def recent_closes(symbol, source, limit=250, as_of=None, available_by=None):
    """Read one source only, optionally bounded to the signal's point-in-time date."""
    with get_engine().connect() as connection:
        rows = connection.execute(text("""SELECT symbol, market_date, close_price, high_price, low_price, volume,
            source, source_timestamp, fetched_at
            FROM market_close
            WHERE symbol=:symbol AND source=:source
              AND (CAST(:as_of AS date) IS NULL OR market_date <= :as_of)
              AND (CAST(:available_by AS timestamptz) IS NULL OR fetched_at <= :available_by)
              AND (CAST(:available_by AS timestamptz) IS NULL OR source_timestamp <= :available_by)
            ORDER BY market_date DESC, id DESC LIMIT :limit"""),
            {"symbol": symbol, "source": source, "as_of": as_of, "available_by": available_by, "limit": limit}).mappings().all()
        return [dict(row) for row in rows]


def refresh_indicator_snapshot(connection, symbol, source):
    """Hitung ulang snapshot satu simbol/sumber di dalam transaksi pemanggil."""
    from .service import calculate_indicator_snapshot
    rows = connection.execute(text("""SELECT symbol,market_date,close_price,high_price,volume,source,source_timestamp,fetched_at
        FROM market_close WHERE symbol=:symbol AND source=:source
        ORDER BY market_date DESC,id DESC LIMIT 250"""), {"symbol": symbol, "source": source}).mappings().all()
    snapshot = calculate_indicator_snapshot(list(rows))
    if snapshot is None:
        return False
    columns = [
        "symbol", "source", "market_date", "close_price", "source_timestamp", "fetched_at", "observations",
        "sma_5", "sma_20", "sma_50", "sma_200", "ema_9", "ema_21", "ema_50", "rsi_14",
        "macd_line", "macd_signal", "macd_histogram", "previous_20_high", "average_volume_20",
        "latest_volume", "volume_ratio_20",
    ]
    params = {key: snapshot[key] for key in columns}
    names = ", ".join(columns)
    values = ", ".join(f":{key}" for key in columns)
    updates = ", ".join(f"{key}=EXCLUDED.{key}" for key in columns if key not in ("symbol", "source"))
    connection.execute(text(f"""INSERT INTO market_indicator ({names}) VALUES ({values})
        ON CONFLICT (symbol,source) DO UPDATE SET {updates}, calculated_at=now()"""), params)
    return True


def screener_rows(source, after, limit=25):
    """Ambil snapshot yang sudah dihitung; request screener tidak menghitung ulang histori."""
    with get_engine().connect() as connection:
        rows = connection.execute(text("""SELECT * FROM market_indicator
            WHERE source=:source AND symbol > :after
            ORDER BY symbol LIMIT :limit"""), {"source": source, "after": after, "limit": limit + 1}).mappings().all()
        more = len(rows) > limit
        selected = list(rows[:limit])
        return [dict(row) for row in selected], more


def fundamentals(symbol, source, as_of, limit, offset):
    with get_engine().connect() as connection:
        rows = connection.execute(text("""SELECT symbol,fiscal_period,metric,value,unit,source,source_url,available_at,fetched_at FROM (SELECT *,row_number() OVER (PARTITION BY symbol,fiscal_period,metric,source ORDER BY available_at DESC,fetched_at DESC,id DESC) AS rn FROM stock_fundamental WHERE symbol=:symbol AND available_at <= :as_of AND fetched_at <= :as_of AND (CAST(:source AS text) IS NULL OR source=:source)) x WHERE rn=1 ORDER BY fiscal_period DESC,metric,source LIMIT :limit OFFSET :offset"""), {"symbol": symbol, "source": source, "as_of": as_of, "limit": limit, "offset": offset}).mappings().all()
        return [{**dict(row), "value": str(row["value"])} for row in rows]


def data_freshness(source="api.co.id", stale_after_days=5):
    """Status de atualizacao por simbolo sem consultar o provider."""
    with get_engine().connect() as connection:
        rows = connection.execute(text("""
            SELECT latest.symbol, latest.market_date, latest.source_timestamp,
                   latest.fetched_at,
                   CASE
                     WHEN latest.market_date >= CURRENT_DATE - (:stale_after_days * INTERVAL '1 day')
                       THEN 'fresh'
                     ELSE 'stale'
                   END AS freshness
            FROM (
                SELECT DISTINCT ON (symbol)
                       symbol, market_date, source_timestamp, fetched_at
                FROM market_close
                WHERE source = :source
                ORDER BY symbol, market_date DESC, id DESC
            ) latest
            ORDER BY latest.symbol
        """), {"source": source, "stale_after_days": stale_after_days}).mappings().all()
        sync = connection.execute(text("""
            SELECT provider, last_attempt, last_success, status
            FROM provider_sync WHERE provider = :source
        """), {"source": source}).mappings().first()
        return {
            "source": source,
            "stale_after_days": stale_after_days,
            "symbols": [dict(row) for row in rows],
            "provider_sync": dict(sync) if sync else None,
        }

def fundamental_summary(symbol, source, as_of):
    """Nilai terakhir per metrik dan sumber yang sudah tersedia pada waktu acuan."""
    with get_engine().connect() as connection:
        rows = connection.execute(text("""
            SELECT symbol, fiscal_period, metric, value, unit, source,
                   source_url, available_at, fetched_at
            FROM (
                SELECT *,
                       row_number() OVER (
                           PARTITION BY metric, source
                           ORDER BY fiscal_period DESC, available_at DESC,
                                    fetched_at DESC, id DESC
                       ) AS rn
                FROM stock_fundamental
                WHERE symbol = :symbol
                  AND available_at <= :as_of
                  AND fetched_at <= :as_of
                  AND (CAST(:source AS text) IS NULL OR source = :source)
            ) latest
            WHERE rn = 1
            ORDER BY source, metric
        """), {"symbol": symbol, "source": source, "as_of": as_of}).mappings().all()
        data = [{**dict(row), "value": str(row["value"])} for row in rows]
        return {
            "symbol": symbol,
            "as_of": as_of,
            "metrics": data,
            "metric_count": len(data),
            "sources": sorted({row["source"] for row in data}),
            "data_status": "reported_fundamental",
        }


def available_sources(data_type):
    """Daftar sumber yang benar-benar memiliki observasi tersimpan untuk jenis data."""
    tables = {
        "prices": ("bei_price_history", "market_date"),
        "fundamentals": ("stock_fundamental", "fiscal_period"),
    }
    if data_type not in tables:
        raise ValueError("Jenis data tidak dikenal")
    table, period_column = tables[data_type]
    stock_filter = "WHERE symbol <> '^JKSE'" if data_type == "prices" else ""
    with get_engine().connect() as connection:
        rows = connection.execute(text(f"""
            SELECT source, COUNT(*) AS records,
                   MIN({period_column}) AS first_period,
                   MAX({period_column}) AS latest_period,
                   MAX(fetched_at) AS last_fetched_at
            FROM {table}
            {stock_filter}
            GROUP BY source
            ORDER BY source
        """)).mappings().all()
        return [
            {
                "id": row["source"],
                "label": row["source"],
                "records": row["records"],
                "first_period": str(row["first_period"]) if row["first_period"] is not None else None,
                "latest_period": str(row["latest_period"]) if row["latest_period"] is not None else None,
                "last_fetched_at": row["last_fetched_at"],
            }
            for row in rows
        ]

def compare_price_sources(symbol, source_a, source_b, start=None, end=None, limit=250):
    """Bandingkan candle per tanggal tanpa menggabungkan atau merata-ratakan harga."""
    params = {
        "symbol": symbol, "source_a": source_a, "source_b": source_b,
        "start": start, "end": end, "limit": limit,
    }
    with get_engine().connect() as connection:
        stats = connection.execute(text("""
            WITH a AS (
                SELECT market_date, close_price FROM market_close
                WHERE symbol=:symbol AND source=:source_a
                  AND (CAST(:start AS date) IS NULL OR market_date >= :start)
                  AND (CAST(:end AS date) IS NULL OR market_date <= :end)
            ), b AS (
                SELECT market_date, close_price FROM market_close
                WHERE symbol=:symbol AND source=:source_b
                  AND (CAST(:start AS date) IS NULL OR market_date >= :start)
                  AND (CAST(:end AS date) IS NULL OR market_date <= :end)
            )
            SELECT
                COUNT(*) FILTER (WHERE a.close_price IS NOT NULL AND b.close_price IS NOT NULL) AS matched_sessions,
                COUNT(*) FILTER (WHERE a.close_price IS NOT NULL AND b.close_price IS NULL) AS only_a_sessions,
                COUNT(*) FILTER (WHERE a.close_price IS NULL AND b.close_price IS NOT NULL) AS only_b_sessions,
                AVG(ABS(a.close_price-b.close_price)) FILTER (
                    WHERE a.close_price IS NOT NULL AND b.close_price IS NOT NULL
                ) AS average_absolute_difference,
                MAX(ABS(a.close_price-b.close_price)) FILTER (
                    WHERE a.close_price IS NOT NULL AND b.close_price IS NOT NULL
                ) AS maximum_absolute_difference,
                AVG(ABS(a.close_price-b.close_price) /
                    NULLIF((ABS(a.close_price)+ABS(b.close_price))/2, 0) * 100) FILTER (
                    WHERE a.close_price IS NOT NULL AND b.close_price IS NOT NULL
                ) AS average_difference_percent,
                MAX(ABS(a.close_price-b.close_price) /
                    NULLIF((ABS(a.close_price)+ABS(b.close_price))/2, 0) * 100) FILTER (
                    WHERE a.close_price IS NOT NULL AND b.close_price IS NOT NULL
                ) AS maximum_difference_percent
            FROM a FULL OUTER JOIN b USING (market_date)
        """), params).mappings().one()
        rows = connection.execute(text("""
            WITH a AS (
                SELECT market_date, close_price, source_timestamp, fetched_at
                FROM market_close WHERE symbol=:symbol AND source=:source_a
                  AND (CAST(:start AS date) IS NULL OR market_date >= :start)
                  AND (CAST(:end AS date) IS NULL OR market_date <= :end)
            ), b AS (
                SELECT market_date, close_price, source_timestamp, fetched_at
                FROM market_close WHERE symbol=:symbol AND source=:source_b
                  AND (CAST(:start AS date) IS NULL OR market_date >= :start)
                  AND (CAST(:end AS date) IS NULL OR market_date <= :end)
            )
            SELECT COALESCE(a.market_date,b.market_date) AS market_date,
                   a.close_price AS close_a, b.close_price AS close_b,
                   a.source_timestamp AS timestamp_a, b.source_timestamp AS timestamp_b,
                   a.fetched_at AS fetched_a, b.fetched_at AS fetched_b
            FROM a FULL OUTER JOIN b USING (market_date)
            ORDER BY COALESCE(a.market_date,b.market_date) DESC
            LIMIT :limit
        """), params).mappings().all()

    from decimal import Decimal
    comparisons = []
    for row in rows:
        a_price, b_price = row["close_a"], row["close_b"]
        absolute = abs(a_price - b_price) if a_price is not None and b_price is not None else None
        denominator = (abs(a_price) + abs(b_price)) / Decimal("2") if absolute is not None else None
        percent = (absolute / denominator * Decimal("100")) if denominator else None
        comparisons.append({
            "market_date": str(row["market_date"]),
            "close_a": str(a_price) if a_price is not None else None,
            "close_b": str(b_price) if b_price is not None else None,
            "absolute_difference": str(absolute) if absolute is not None else None,
            "difference_percent": str(percent) if percent is not None else None,
            "match_status": "matched" if absolute is not None else ("only_a" if a_price is not None else "only_b"),
            "timestamp_a": row["timestamp_a"], "timestamp_b": row["timestamp_b"],
            "fetched_a": row["fetched_a"], "fetched_b": row["fetched_b"],
        })
    return {
        "symbol": symbol, "source_a": source_a, "source_b": source_b,
        "start": str(start) if start else None, "end": str(end) if end else None,
        "summary": {
            key: str(stats[key]) if stats[key] is not None and key.endswith(("difference","percent")) else stats[key]
            for key in (
                "matched_sessions", "only_a_sessions", "only_b_sessions",
                "average_absolute_difference", "maximum_absolute_difference",
                "average_difference_percent", "maximum_difference_percent",
            )
        },
        "comparisons": comparisons,
        "returned": len(comparisons), "limit": limit,
    }
