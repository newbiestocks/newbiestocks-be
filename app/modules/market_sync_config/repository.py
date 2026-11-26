"""Global runtime settings for nightly market synchronization."""
import json
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException
from sqlalchemy import text
from app.db.connection import get_engine


_FIELDS = (
    "enabled", "schedule_time", "timezone", "provider", "api_co_id_enabled",
    "yahoo_enabled", "max_symbols", "expected_symbol_count", "max_pages",
    "retries", "retry_delay_seconds", "symbol_timeout_seconds", "pause_seconds",
    "health_check_enabled", "health_max_age_minutes",
)


def _serialize(row):
    result = dict(row)
    if result.get("schedule_time") is not None:
        result["schedule_time"] = result["schedule_time"].strftime("%H:%M")
    return result


def get_config():
    with get_engine().connect() as connection:
        row = connection.execute(text(
            "SELECT " + ", ".join(_FIELDS) + ", updated_by, updated_at, last_run_local_date, last_run_at, last_run_status "
            "FROM system_market_sync_config WHERE id=1"
        )).mappings().first()
    if row is None:
        raise HTTPException(503, "Konfigurasi sinkronisasi belum diinisialisasi")
    return _serialize(row)


def update_config(actor_id, changes):
    unknown = set(changes) - set(_FIELDS)
    if unknown:
        raise ValueError("Field konfigurasi tidak dikenal")
    if "timezone" in changes:
        try:
            ZoneInfo(changes["timezone"])
        except (ZoneInfoNotFoundError, TypeError):
            raise HTTPException(422, "Zona waktu tidak dikenal") from None
    if changes.get("provider") == "api.co.id" and not changes.get("api_co_id_enabled", True):
        # Provider can remain selected while disabled; scheduler will safely skip it.
        pass
    with get_engine().begin() as connection:
        connection.execute(text("SELECT pg_advisory_xact_lock(902341002)"))
        previous = connection.execute(text(
            "SELECT " + ", ".join(_FIELDS) + " FROM system_market_sync_config WHERE id=1 FOR UPDATE"
        )).mappings().first()
        if previous is None:
            raise HTTPException(503, "Konfigurasi sinkronisasi belum diinisialisasi")
        merged = dict(previous)
        merged.update(changes)
        if merged["enabled"] and merged["provider"] == "api.co.id" and not merged["api_co_id_enabled"]:
            raise HTTPException(422, "Aktifkan persetujuan API.co.id sebelum mengaktifkan sinkronisasi.")
        if merged["enabled"] and merged["provider"] == "yahoo.finance" and not merged["yahoo_enabled"]:
            raise HTTPException(422, "Aktifkan opt-in Yahoo sebelum mengaktifkan sinkronisasi.")
        assignments = ", ".join(f"{key}=:{key}" for key in _FIELDS if key in changes or key == "enabled")
        params = {key: merged[key] for key in _FIELDS}
        params["actor_id"] = actor_id
        connection.execute(text(
            f"UPDATE system_market_sync_config SET {assignments}, updated_by=:actor_id, updated_at=now() WHERE id=1"
        ), params)
        after = connection.execute(text(
            "SELECT " + ", ".join(_FIELDS) + ", updated_by, updated_at, last_run_local_date, last_run_at, last_run_status FROM system_market_sync_config WHERE id=1"
        )).mappings().one()
        before_json = {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in dict(previous).items()}
        after_json = {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in dict(after).items()}
        connection.execute(text(
            "INSERT INTO system_market_sync_config_audit(actor_id,before_config,after_config) "
            "VALUES (:actor,CAST(:before AS jsonb),CAST(:after AS jsonb))"
        ), {"actor": actor_id, "before": json.dumps(before_json), "after": json.dumps(after_json)})
        final = dict(after)
        final.update({"updated_by": actor_id})
        return _serialize(final)
