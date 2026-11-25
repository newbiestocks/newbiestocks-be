"""Data point-in-time dan riwayat backtest terisolasi."""
import json
from datetime import timedelta
from fastapi import HTTPException
from sqlalchemy import text
from app.db.connection import get_engine

def load_bars(connection, symbol, source, start, end):
    rows = connection.execute(text("SELECT market_date,close_price,source_timestamp,fetched_at FROM market_close WHERE symbol=:symbol AND source=:source AND market_date BETWEEN :warmup AND :end ORDER BY market_date LIMIT 1001"), {'symbol':symbol, 'source':source, 'warmup':start - timedelta(days=365), 'end':end}).mappings().all()
    if len(rows) > 1000: raise HTTPException(422, 'Terlalu banyak baris untuk satu simulasi')
    return [dict(row) for row in rows]

def store(connection, uid, request_id, request_hash, parameters, result):
    row = connection.execute(text("INSERT INTO backtest_run(user_id,request_id,request_hash,strategy_version,parameters,result) VALUES (:uid,:rid,:hash,:version,CAST(:parameters AS jsonb),CAST(:result AS jsonb)) ON CONFLICT(user_id,request_id) DO NOTHING RETURNING id"), {'uid':uid,'rid':str(request_id),'hash':request_hash,'version':result['strategy_version'],'parameters':json.dumps(parameters),'result':json.dumps(result)}).mappings().first()
    if row: return {'id':row['id'], 'replayed':False}
    previous = connection.execute(text('SELECT id,request_hash FROM backtest_run WHERE user_id=:uid AND request_id=:rid'), {'uid':uid,'rid':str(request_id)}).mappings().one()
    if previous['request_hash'] != request_hash: raise HTTPException(409, 'ID permintaan sudah dipakai untuk parameter berbeda')
    return {'id':previous['id'], 'replayed':True}

def list_runs(uid, limit, offset):
    with get_engine().connect() as connection:
        rows = connection.execute(text('SELECT id,strategy_version,parameters,created_at FROM backtest_run WHERE user_id=:uid ORDER BY id DESC LIMIT :limit OFFSET :offset'), {'uid':uid,'limit':limit,'offset':offset}).mappings().all()
        return [dict(row) for row in rows]

def get_run(uid, run_id):
    with get_engine().connect() as connection:
        row = connection.execute(text('SELECT id,strategy_version,parameters,result,created_at FROM backtest_run WHERE user_id=:uid AND id=:id'), {'uid':uid,'id':run_id}).mappings().first()
        if not row: raise HTTPException(404, 'Backtest tidak ditemukan')
        return dict(row)
