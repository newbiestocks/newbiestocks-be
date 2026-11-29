"""Position-owned advisory trailing state. No broker orders are placed."""
from decimal import Decimal, ROUND_CEILING
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import text

from app.db.connection import get_engine
from .bei_queries import read_history
from .risk_management import calculate_atr, calculate_trading_plan
from .tick import tick_size


def read(uid, kind, account_id, symbol):
    if kind == 'paper':
        from app.modules.paper.repository import owned
    elif kind == 'portfolio':
        from app.modules.portfolio.repository import owned
    else:
        raise ValueError('unknown position kind')
    with get_engine().connect() as conn:
        owned(conn, uid, account_id)
        args = {'kind': kind, 'account': account_id, 'symbol': symbol}
        state = conn.execute(text('SELECT cycle_id,peak_price,atr,stop_price,source,market_date,previous_close,tick_size,updated_at FROM position_trailing_state WHERE kind=:kind AND account_id=:account AND symbol=:symbol'), args).mappings().first()
        history = conn.execute(text('SELECT cycle_id,peak_price,atr,stop_price,source,market_date,previous_close,tick_size,created_at FROM position_trailing_history WHERE kind=:kind AND account_id=:account AND symbol=:symbol ORDER BY id DESC LIMIT 100'), args).mappings().all()
        def serialize(row):
            return {k: str(v) if isinstance(v, Decimal) else v for k, v in row.items()}
        return {'state': serialize(state) if state else None, 'history': [serialize(row) for row in history]}


def reset_for_new_position(connection, kind, account_id, symbol, old_qty, new_qty):
    if old_qty == 0 and new_qty > 0:
        connection.execute(text('DELETE FROM position_trailing_state WHERE kind=:kind AND account_id=:account AND symbol=:symbol'),
                           {'kind': kind, 'account': account_id, 'symbol': symbol})


def update(uid, kind, account_id, symbol, source, peak):
    if kind == 'paper':
        from app.modules.paper.repository import owned
        table, key = 'paper_position', 'account_id'
    elif kind == 'portfolio':
        from app.modules.portfolio.repository import owned
        table, key = 'portfolio_position', 'portfolio_id'
    else:
        raise ValueError('unknown position kind')
    with get_engine().begin() as conn:
        owned(conn, uid, account_id, lock=True)
        fields = 'quantity,cost_basis,stop_price' if kind == 'paper' else 'quantity,cost_basis'
        position = conn.execute(text(f'SELECT {fields} FROM {table} WHERE {key}=:account AND symbol=:symbol'),
                                {'account': account_id, 'symbol': symbol}).mappings().first()
        if not position or position['quantity'] <= 0:
            raise HTTPException(404, 'Posisi aktif tidak ditemukan')
        if source == 'bei.public.eod':
            # Separate read-only connection: the owned account transaction also writes state.
            bars = read_history(symbol=symbol, source=source, limit=20, projection='analysis')
        else:
            # Retain explicit legacy sources for callers with existing stored histories.
            bars = conn.execute(text('''SELECT market_date,high_price,low_price,close_price,volume
                FROM market_close WHERE symbol=:symbol AND source=:source ORDER BY market_date DESC,id DESC LIMIT 20'''),
                {'symbol': symbol, 'source': source}).mappings().all()
        state = conn.execute(text('SELECT * FROM position_trailing_state WHERE kind=:kind AND account_id=:account AND symbol=:symbol'),
                             {'kind': kind, 'account': account_id, 'symbol': symbol}).mappings().first()
        entry = position['cost_basis'] / position['quantity']
        effective_peak = max(entry, peak, state['peak_price'] if state else entry)
        try:
            plan = calculate_trading_plan(bars, entry, effective_peak)
            if plan is None:
                raise HTTPException(422, 'Histori OHLC belum cukup untuk menghitung ATR 14')
            tick = tick_size(bars[0]['close_price'])
            previous_stop = max(state['stop_price'] if state else Decimal(0),
                                position['stop_price'] if kind == 'paper' else Decimal(0))
            monotonic = (previous_stop / tick).to_integral_value(rounding=ROUND_CEILING) * tick
            stop = max(monotonic, plan['trailing_stop']['current'])
        except (ValueError, ArithmeticError) as exc:
            raise HTTPException(422, str(exc)) from None
        values = {'kind': kind, 'account': account_id, 'symbol': symbol,
                  'cycle': state['cycle_id'] if state else str(uuid4()), 'peak': effective_peak,
                  'atr': calculate_atr(bars), 'stop': stop, 'source': source,
                  'market_date': bars[0]['market_date'], 'previous_close': bars[0]['close_price'], 'tick': tick}
        conn.execute(text('''INSERT INTO position_trailing_state(kind,account_id,symbol,cycle_id,peak_price,atr,stop_price,source,market_date,previous_close,tick_size)
            VALUES (:kind,:account,:symbol,:cycle,:peak,:atr,:stop,:source,:market_date,:previous_close,:tick)
            ON CONFLICT(kind,account_id,symbol) DO UPDATE SET peak_price=EXCLUDED.peak_price,
            atr=EXCLUDED.atr,stop_price=EXCLUDED.stop_price,source=EXCLUDED.source,market_date=EXCLUDED.market_date,
            previous_close=EXCLUDED.previous_close,tick_size=EXCLUDED.tick_size,updated_at=now()'''), values)
        conn.execute(text('''INSERT INTO position_trailing_history(kind,account_id,symbol,cycle_id,peak_price,atr,stop_price,source,market_date,previous_close,tick_size)
            VALUES (:kind,:account,:symbol,:cycle,:peak,:atr,:stop,:source,:market_date,:previous_close,:tick)'''), values)
        return {'symbol': symbol, 'cycle_id': values['cycle'], 'peak_price': str(effective_peak),
                'atr': str(values['atr']), 'trailing_stop': str(stop), 'source': source,
                'market_date': bars[0]['market_date'], 'tick_size': str(tick), 'advisory_only': True}
