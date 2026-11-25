"""Pembacaan dan penyimpanan registry model."""
import json
from datetime import timedelta, timezone
from sqlalchemy import text
from app.db.connection import get_engine

def load_prices(symbol, source, cutoff):
    with get_engine().connect() as connection:
        rows = connection.execute(text("SELECT market_date,close_price,source_timestamp,fetched_at FROM market_close WHERE symbol=:symbol AND source=:source AND source_timestamp <= :cutoff AND fetched_at <= :cutoff AND market_date BETWEEN '1900-01-01' AND :cutoff_day ORDER BY market_date LIMIT 5001"), {'symbol':symbol,'source':source,'cutoff':cutoff,'cutoff_day':cutoff.astimezone(timezone(timedelta(hours=7))).date()}).mappings().all()
        if len(rows) > 5000: raise ValueError('Data terlalu banyak; batasi dataset sebelum training')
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
