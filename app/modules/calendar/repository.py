"""Baca kalender yang sudah diimpor."""
from sqlalchemy import text
from app.db.connection import get_engine

def list_events(start, end, limit, offset):
    with get_engine().connect() as connection:
        rows = connection.execute(text("SELECT id,title,region,scheduled_at,importance,source,source_url,fetched_at FROM calendar_event WHERE scheduled_at >= :start AND scheduled_at < :end ORDER BY scheduled_at,id LIMIT :limit OFFSET :offset"), {'start':start,'end':end,'limit':limit,'offset':offset}).mappings().all()
        return [dict(row) for row in rows]
