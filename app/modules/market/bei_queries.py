"""Shared BEI formula reads; SQL definitions are loaded from the database."""
from app.db.connection import get_engine
from app.db.formula import execute_formula


def history_request(symbol=None, start=None, end=None, source='bei.public.eod', available_by=None, limit=100, offset=0, projection='summary'):
    if projection not in {'summary', 'analysis'}:
        raise ValueError('Proyeksi histori BEI tidak dikenal')
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise ValueError('Limit histori BEI harus antara 1 dan 500')
    if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
        raise ValueError('Offset histori BEI tidak valid')
    if start and end and start > end:
        raise ValueError('Tanggal awal melebihi tanggal akhir')
    return f'bei.history.{projection}', dict(symbol=symbol, source=source, start=start, end=end, available_by=available_by), limit, offset


def read_history(**filters):
    name, params, limit, offset = history_request(**filters)
    with get_engine().connect() as connection:
        return execute_formula(connection, name, params, limit=limit, offset=offset)


def read_dates(limit=500, offset=0):
    history_request(limit=limit, offset=offset)
    with get_engine().connect() as connection:
        return [row['market_date'] for row in execute_formula(connection, 'bei.dates', {}, limit=limit, offset=offset)]
