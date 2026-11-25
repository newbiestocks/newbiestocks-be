"""Backtest tidak boleh menggunakan data sebelum waktu tersedianya."""
import os
import secrets
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from app.modules.backtest import engine
from app.modules.backtest.schema import BacktestInput


def parameters():
    return BacktestInput(request_id=uuid4(), symbol='BBCA', source='test', start=date(2025,1,21), end=date(2025,1,25), initial_cash='1000000', buy_fee_fraction='0', sell_fee_fraction='0', slippage_fraction='0', risk_fraction='0.01', max_allocation_fraction='0.20', stop_fraction='0.02', lot_size=100, max_liquid_shares=100000)

def sample_bars(late=False):
    result = []
    for index, price in enumerate([100] * 20 + [120,119,110,109,108]):
        day = date(2025,1,1) + timedelta(days=index)
        source_time = datetime.combine(day,time(9,0),tzinfo=timezone.utc)
        fetched = datetime(2026,1,1,tzinfo=timezone.utc) if late else source_time + timedelta(hours=1)
        result.append({'market_date':day,'close_price':Decimal(price),'source_timestamp':source_time,'fetched_at':fetched})
    return result

def test_no_future_information_and_gap_loss():
    result = engine.run(parameters(), sample_bars())
    assert result['status'] == 'complete'
    assert [row['side'] for row in result['trades']] == ['BUY', 'SELL']
    assert result['trades'][0]['date'] == '2025-01-22'
    assert result['trades'][1]['date'] == '2025-01-24'
    assert Decimal(result['trades'][1]['realized_pnl']) < Decimal('-10000')
    late = engine.run(parameters(), sample_bars(late=True))
    assert late['status'] == 'incomplete' and late['trades'] == []
    assert late['metrics']['return_percent'] is None

@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Memerlukan database test khusus')
def test_backtest_is_idempotent_and_user_isolated():
    from app.core.security import hash_token
    from app.db.connection import get_engine
    from app.main import app
    from app.modules.auth import repository as auth_repository
    db = get_engine()
    suffix = secrets.token_hex(7)
    emails = [f'backtest-{suffix}-{index}@example.invalid' for index in range(2)]
    tokens = [secrets.token_urlsafe(32), secrets.token_urlsafe(32)]
    source = f'test-backtest-{suffix}'
    ids = []
    try:
        for email, token in zip(emails, tokens):
            auth_repository.create_user(email, 'test-only')
            user = auth_repository.find_user(email); ids.append(user['id'])
            auth_repository.create_session(hash_token(token), user['id'], datetime.now(timezone.utc) + timedelta(hours=1))
        with db.begin() as conn:
            for row in sample_bars():
                conn.execute(text("INSERT INTO market_close(symbol,market_date,close_price,source,source_timestamp,fetched_at,data_status) VALUES ('BBCA',:day,:price,:source,:stamp,:fetched,'historical')"), {'day':row['market_date'], 'price':row['close_price'], 'source':source, 'stamp':row['source_timestamp'], 'fetched':row['fetched_at']})
        payload = parameters().model_dump(mode='json'); payload['source'] = source
        headers = {'Origin':'http://localhost:5173'}
        with TestClient(app) as first, TestClient(app) as second:
            assert first.post('/api/v1/backtests', headers=headers, json=payload).status_code == 401
            first.cookies.set('newbiestock_session', tokens[0]); second.cookies.set('newbiestock_session', tokens[1])
            assert first.post('/api/v1/backtests', json=payload).status_code == 403
            response = first.post('/api/v1/backtests', headers=headers, json=payload)
            assert response.status_code == 201
            run_id = response.json()['data']['id']
            assert first.post('/api/v1/backtests', headers=headers, json=payload).json()['data']['replayed'] is True
            assert first.post('/api/v1/backtests', headers=headers, json={**payload,'initial_cash':'2000000'}).status_code == 409
            assert second.get(f'/api/v1/backtests/{run_id}').status_code == 404
            with db.begin() as conn:
                conn.execute(text('DELETE FROM cfg_user_role WHERE user_id=:id'), {'id':ids[1]})
            assert second.get('/api/v1/backtests').status_code == 403
            data = first.get(f'/api/v1/backtests/{run_id}').json()['data']
            assert data['result']['status'] == 'complete' and len(data['result']['dataset']['sha256']) == 64
            assert len(data['result']['trades']) == 2
    finally:
        with db.begin() as conn:
            for uid in ids: conn.execute(text('DELETE FROM backtest_run WHERE user_id=:id'), {'id':uid})
            conn.execute(text('DELETE FROM market_close WHERE source=:source'), {'source':source})
            for email in emails: conn.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email':email})
