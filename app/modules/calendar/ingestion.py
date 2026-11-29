"""Operator-triggered official calendar sync with a global database cooldown."""
import json
import logging
from pathlib import Path
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from .provider import fetch_bi_calendar, URL
from app.db.connection import get_engine

logger=logging.getLogger(__name__)


def sync_calendar(actor_id):
    config=json.loads((Path(__file__).resolve().parents[3]/'config/calendar_sources.json').read_text(encoding='utf-8'))
    if not isinstance(config['bi_rdg_enabled'],bool) or config.get('bps_enabled') is not False:raise HTTPException(503,'Konfigurasi sumber kalender tidak didukung.')
    if not config['bi_rdg_enabled']:raise HTTPException(503,'Sumber kalender BI belum diaktifkan.')
    if config['bi_rdg_url']!=URL or config['importance'] not in {'low','medium','high'}:raise HTTPException(503,'Konfigurasi kalender perlu diperiksa.')
    cooldown=config['cooldown_seconds']
    if isinstance(cooldown,bool) or not isinstance(cooldown,int) or not 300<=cooldown<=86400:raise HTTPException(503,'Konfigurasi jeda kalender tidak valid.')
    with get_engine().begin() as connection:
        claimed=connection.execute(text("""INSERT INTO provider_sync(provider,last_attempt,status)
            VALUES ('calendar.bi.rdg',now(),'running') ON CONFLICT(provider)
            DO UPDATE SET last_attempt=now(),status='running'
            WHERE provider_sync.last_attempt < now() - make_interval(secs => :cooldown)
            RETURNING provider"""),{'cooldown':cooldown}).first()
    if not claimed:raise HTTPException(429,f'Jadwal baru saja diambil atau proses masih berjalan. Tunggu {cooldown // 60} menit.')
    try:
        events=fetch_bi_calendar()
        inserted=updated=0
        with get_engine().begin() as connection:
            for event in events:
                flag=connection.execute(text("""INSERT INTO calendar_event(title,region,scheduled_at,scheduled_date,importance,source,source_url)
                    VALUES (:title,:region,:scheduled_at,:scheduled_date,:importance,:source,:source_url)
                    ON CONFLICT(source_url,title) WHERE scheduled_at IS NULL DO UPDATE
                    SET scheduled_date=EXCLUDED.scheduled_date,importance=EXCLUDED.importance,fetched_at=now()
                    RETURNING (xmax=0) AS inserted"""),{**event,'importance':config['importance']}).scalar_one()
                inserted+=int(flag);updated+=int(not flag)
            connection.execute(text("UPDATE provider_sync SET status='ok',last_success=now() WHERE provider='calendar.bi.rdg'"))
    except Exception as exc:
        try:
            with get_engine().begin() as connection:
                connection.execute(text("UPDATE provider_sync SET status='failed' WHERE provider='calendar.bi.rdg'"))
        except SQLAlchemyError:pass
        logger.warning('Calendar sync failed actor_id=%s error_type=%s',actor_id,type(exc).__name__)
        raise HTTPException(503,'Kalender resmi belum dapat diambil. Jadwal tersimpan tetap tersedia.') from None
    logger.info('Calendar sync actor_id=%s inserted=%s updated=%s',actor_id,inserted,updated)
    return {'source':'bi.calendar.rdg','processed':len(events),'inserted':inserted,'updated':updated,'time_precision':'date'}
