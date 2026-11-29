"""Pembacaan dan penyimpanan registry model."""
import json
from datetime import timedelta, timezone

from sqlalchemy import text

from app.db.connection import get_engine


def data_readiness():
    """Inventory stored rows in one snapshot; counts do not prove PIT samples."""
    minimum = 125
    with get_engine().connect() as connection:
        coverage = connection.execute(text("""
            SELECT
                (SELECT count(*) FROM bei_eod_summary) AS bei_rows,
                (SELECT count(DISTINCT market_date) FROM bei_eod_summary) AS bei_sessions,
                (SELECT count(DISTINCT symbol) FROM bei_eod_summary) AS bei_symbols,
                (SELECT count(*) FROM (
                    SELECT symbol FROM bei_eod_summary GROUP BY symbol
                    HAVING count(DISTINCT market_date) >= :minimum
                ) covered_bei) AS bei_symbols_with_min_sessions,
                (SELECT count(*) FROM market_close
                    WHERE symbol='^JKSE' AND source='yahoo.finance') AS ihsg_rows,
                (SELECT count(DISTINCT market_date) FROM market_close
                    WHERE symbol='^JKSE' AND source='yahoo.finance') AS ihsg_sessions,
                (SELECT count(DISTINCT symbol) FROM (
                    SELECT symbol,source FROM market_close WHERE symbol<>'^JKSE'
                    GROUP BY symbol,source HAVING count(DISTINCT market_date) >= :minimum
                ) covered_training) AS training_symbols_with_min_sessions,
                (SELECT count(*) FROM news_article) AS news_rows,
                (SELECT count(*) FROM calendar_event) AS calendar_rows,
                (SELECT count(*) FROM stock_fundamental) AS fundamental_rows,
                (SELECT count(*) FROM model_registry) AS model_rows
        """), {'minimum': minimum}).mappings().one()
    return {
        'bei': {
            'rows': coverage['bei_rows'], 'sessions': coverage['bei_sessions'],
            'symbols': coverage['bei_symbols'],
            'symbols_with_min_sessions': coverage['bei_symbols_with_min_sessions'],
            'min_sessions': minimum,
        },
        'ihsg': {'rows': coverage['ihsg_rows'], 'sessions': coverage['ihsg_sessions']},
        'training_stocks': {
            'symbols_with_min_sessions': coverage['training_symbols_with_min_sessions'],
            'min_sessions': minimum,
        },
        'news': {'rows': coverage['news_rows']},
        'calendar': {'rows': coverage['calendar_rows']},
        'fundamentals': {'rows': coverage['fundamental_rows']},
        'models': {'rows': coverage['model_rows']},
        # These describe the current trainer inputs, never deployment eligibility.
        'bei_training_connected': False,
        'news_training_connected': False,
        'calendar_training_connected': False,
    }


def load_prices(symbol, source, cutoff):
    """Load the latest <=5000 distinct point-in-time sessions, oldest first."""
    cutoff_day = cutoff.astimezone(timezone(timedelta(hours=7))).date()
    with get_engine().connect() as connection:
        rows = connection.execute(text("""
            SELECT market_date, close_price, source_timestamp, fetched_at
            FROM (
                SELECT market_date, close_price, source_timestamp, fetched_at
                FROM (
                    SELECT market_date, close_price, source_timestamp, fetched_at,
                           row_number() OVER (
                               PARTITION BY market_date
                               ORDER BY source_timestamp DESC, fetched_at DESC, id DESC
                           ) AS session_rank
                    FROM market_close
                    WHERE symbol=:symbol
                      AND source=:source
                      AND source_timestamp <= :cutoff
                      AND fetched_at <= :cutoff
                      AND market_date <= :cutoff_day
                ) point_in_time
                WHERE session_rank=1
                ORDER BY market_date DESC
                LIMIT 5000
            ) latest_sessions
            ORDER BY market_date ASC
        """), {
            "symbol": symbol,
            "source": source,
            "cutoff": cutoff,
            "cutoff_day": cutoff_day,
        }).mappings().all()
        return [dict(row) for row in rows]


def save_model(model):
    with get_engine().begin() as connection:
        connection.execute(text("INSERT INTO model_registry(version,model_type,status,symbol,source,feature_version,training_cutoff,dataset_hash,artifact_hash,artifact,evaluation) VALUES (:version,:model_type,'research',:symbol,:source,:feature_version,:cutoff,:dataset_hash,:artifact_hash,CAST(:artifact AS jsonb),CAST(:evaluation AS jsonb))"), {**model,'artifact':json.dumps(model['artifact']),'evaluation':json.dumps(model['evaluation'])})


def list_models(limit, offset):
    with get_engine().connect() as connection:
        rows = connection.execute(text("SELECT id,version,model_type,status,symbol,source,feature_version,training_cutoff,dataset_hash,artifact_hash,evaluation,created_at FROM model_registry ORDER BY id DESC LIMIT :limit OFFSET :offset"), {'limit':limit,'offset':offset}).mappings().all()
        return [dict(row) for row in rows]


def get_model(model_id):
    with get_engine().connect() as connection:
        row = connection.execute(text("SELECT id,version,model_type,status,symbol,source,feature_version,training_cutoff,dataset_hash,artifact_hash,evaluation,created_at FROM model_registry WHERE id=:id"), {'id':model_id}).mappings().first()
        return dict(row) if row else None


def get_model_for_preview(model_id):
    """Artifact lengkap hanya dibaca untuk preview riset dengan pemeriksaan hash di service."""
    with get_engine().connect() as connection:
        row = connection.execute(text("""
            SELECT id, version, model_type, status, symbol, source, feature_version,
                   training_cutoff, dataset_hash, artifact_hash, artifact, evaluation, created_at
            FROM model_registry WHERE id=:id
        """), {"id": model_id}).mappings().first()
        return dict(row) if row else None


def load_recent_prices(symbol, source, cutoff, limit=21):
    """Read the latest point-in-time candles for a model preview."""
    with get_engine().connect() as connection:
        rows = connection.execute(text("""
            SELECT market_date, close_price, source_timestamp, fetched_at
            FROM (
                SELECT id, market_date, close_price, source_timestamp, fetched_at
                FROM market_close
                WHERE symbol=:symbol AND source=:source
                  AND source_timestamp <= :cutoff AND fetched_at <= :cutoff
                  AND market_date <= :cutoff_day
                ORDER BY market_date DESC, id DESC
                LIMIT :limit
            ) recent
            ORDER BY market_date, id
        """), {
            "symbol": symbol, "source": source, "cutoff": cutoff,
            "cutoff_day": cutoff.astimezone(timezone(timedelta(hours=7))).date(),
            "limit": limit,
        }).mappings().all()
        return [dict(row) for row in rows]
