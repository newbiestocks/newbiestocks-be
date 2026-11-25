"""Otorisasi, pembatasan kerja, dan pencatatan hasil backtest."""
import hashlib
import json
from fastapi import HTTPException
from sqlalchemy import text
from app.db.connection import get_engine
from app.modules.auth import repository as auth_repository
from app.modules.auth import service as auth_service
from app.modules.market.service import authorize as authorize_market
from . import engine, repository

def authorize(token):
    user = auth_service.current_user(token)
    if not user: raise HTTPException(401, 'Silakan login')
    _, permissions = auth_repository.account_permissions(user['id'])
    if 'backtest.run' not in permissions: raise HTTPException(403, 'Anda tidak memiliki izin backtest')
    return user['id']

def run(token, payload):
    uid = authorize(token)
    authorize_market(token)
    parameters = payload.model_dump(mode='json')
    canonical = json.dumps(parameters, sort_keys=True, separators=(',', ':'))
    digest = hashlib.sha256(canonical.encode()).hexdigest()
    # Kunci nonblocking mencegah dua simulasi berat bersamaan dari satu pengguna.
    with get_engine().begin() as guard:
        locked = guard.execute(text("SELECT pg_try_advisory_xact_lock(hashtextextended(:key,0))"), {'key':f'backtest:{uid}'}).scalar_one()
        if not locked: raise HTTPException(429, 'Backtest lain masih berjalan')
        prior = guard.execute(text('SELECT id,request_hash FROM backtest_run WHERE user_id=:uid AND request_id=:rid'), {'uid':uid,'rid':str(payload.request_id)}).mappings().first()
        if prior:
            if prior['request_hash'] != digest: raise HTTPException(409, 'ID permintaan sudah dipakai untuk parameter berbeda')
            return {'id':prior['id'], 'replayed':True}
        recent = guard.execute(text("SELECT EXISTS(SELECT 1 FROM backtest_run WHERE user_id=:uid AND created_at > now() - interval '5 seconds')"), {'uid':uid}).scalar_one()
        if recent: raise HTTPException(429, 'Tunggu beberapa detik sebelum menjalankan backtest lagi')
        bars = repository.load_bars(guard, payload.symbol, payload.source, payload.start, payload.end)
        if not bars: raise HTTPException(404, 'Data untuk simbol dan sumber tidak ditemukan')
        result = engine.run(payload, bars)
        manifest = [{'market_date':str(row['market_date']), 'close_price':str(row['close_price']), 'source_timestamp':row['source_timestamp'].isoformat(), 'fetched_at':row['fetched_at'].isoformat()} for row in bars]
        dataset = json.dumps(manifest, sort_keys=True, separators=(',', ':'))
        result['dataset'] = {'sha256':hashlib.sha256(dataset.encode()).hexdigest(), 'rows':len(bars), 'latest_fetched_at':max(row['fetched_at'] for row in bars).isoformat()}
        return repository.store(guard, uid, payload.request_id, digest, parameters, result)
