"""Once-per-day BEI publication guard shared by API, CLI and scheduler."""
from datetime import datetime
from fastapi import HTTPException
from sqlalchemy import text
from app.db.connection import get_engine
from . import intelligence

LOCK_ID = 739284611


def publication_status():
    day = datetime.now(intelligence.WIB).date()
    with get_engine().connect() as connection:
        row = connection.execute(text("SELECT count(*) AS total,max(created_at) AS published_at FROM market_signal WHERE is_current AND source='bei.public.eod' AND signal_date=:day"), {'day': day}).mappings().one()
    return {'signal_date': day, 'published': bool(row['total']), 'total': row['total'], 'published_at': row['published_at']}


def publish_bei_once(symbols=None, sources=None, signal_date=None):
    with get_engine().connect().execution_options(isolation_level='AUTOCOMMIT') as guard:
        locked = guard.execute(text('SELECT pg_try_advisory_lock(:key)'), {'key': LOCK_ID}).scalar()
        if not locked:
            raise HTTPException(409, 'Analisis sedang dihitung. Tunggu lalu perbarui hasil.')
        try:
            day = signal_date or datetime.now(intelligence.WIB).date()
            if day != datetime.now(intelligence.WIB).date():
                raise HTTPException(422, 'Penyimpanan hasil terkini hanya menerima analisis hari ini WIB.')
            exists = guard.execute(text("SELECT EXISTS (SELECT 1 FROM market_signal WHERE is_current AND source='bei.public.eod' AND signal_date=:day)"), {'day': day}).scalar()
            if exists:
                raise HTTPException(409, 'Analisis BEI untuk tanggal ini sudah dihitung. Hanya satu kali per hari WIB.')
            return intelligence._publish_daily(symbols=symbols, sources=sources or ['bei.public.eod'], signal_date=day)
        finally:
            guard.execute(text('SELECT pg_advisory_unlock(:key)'), {'key': LOCK_ID})


def publish_current_bei():
    day = datetime.now(intelligence.WIB).date()
    rows = intelligence.publish_daily(sources=['bei.public.eod'], signal_date=day)
    return {'signal_date': day, 'source': 'bei.public.eod', 'total': len(rows),
            'counts': {name: sum(row['signal'] == name for row in rows) for name in ('BUY', 'HOLD', 'SELL', 'NO SIGNAL')}}
