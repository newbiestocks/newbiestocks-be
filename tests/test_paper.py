"""Verifica risco, idempotensi e isolasi da simulasi sem broker."""
import os
import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Memerlukan database test khusus')
def test_paper_order_risk_and_user_isolation():
    from app.core.security import hash_token
    from app.db.connection import get_engine
    from app.main import app
    from app.modules.auth import repository
    engine = get_engine()
    emails = [f'paper-{secrets.token_hex(8)}@example.invalid' for _ in range(2)]
    tokens = [secrets.token_urlsafe(32), secrets.token_urlsafe(32)]
    account_id = None
    headers = {'Origin': 'http://localhost:5173'}
    try:
        for email, token in zip(emails, tokens):
            repository.create_user(email, 'test-only')
            user = repository.find_user(email)
            repository.create_session(hash_token(token), user['id'], datetime.now(timezone.utc) + timedelta(hours=1))
        with TestClient(app) as owner, TestClient(app) as other:
            assert owner.get('/api/v1/paper/accounts').status_code == 401
            owner.cookies.set('newbiestock_session', tokens[0]); other.cookies.set('newbiestock_session', tokens[1])
            assert owner.put('/api/v1/notification-settings', headers=headers, json={'in_app_enabled':True}).status_code == 200
            account = {'name': 'Simulasi', 'initial_cash': '1000000', 'buy_fee':'0', 'sell_fee':'0', 'slippage':'0', 'risk_fraction':'0.01', 'max_portfolio_risk':'0.02', 'max_allocation':'0.2', 'lot_size':100, 'max_positions':2}
            response = owner.post('/api/v1/paper/accounts', headers=headers, json=account)
            assert response.status_code == 201
            account_id = response.json()['data']['id']
            assert other.get(f'/api/v1/paper/accounts/{account_id}').status_code == 404
            endpoint = f'/api/v1/paper/accounts/{account_id}/orders'
            order = {'request_id':str(uuid4()), 'symbol':'bbca', 'side':'BUY', 'quantity':100, 'reference_price':'1000', 'stop_price':'950', 'liquid_shares':1000}
            assert owner.post(endpoint, json=order).status_code == 403
            assert other.post(endpoint, headers=headers, json=order).status_code == 404
            assert owner.post(endpoint, headers=headers, json={**order, 'quantity':101}).status_code == 422
            assert owner.post(endpoint, headers=headers, json={**order, 'liquid_shares':0}).status_code == 422
            assert owner.post(endpoint, headers=headers, json={**order, 'stop_price':'800'}).status_code == 422
            assert owner.post(endpoint, headers=headers, json=order).json()['data']['replayed'] is False
            assert owner.post(endpoint, headers=headers, json=order).json()['data']['replayed'] is True
            assert owner.post(endpoint, headers=headers, json={**order, 'reference_price':'1001'}).status_code == 409
            details = owner.get(f'/api/v1/paper/accounts/{account_id}').json()['data']
            assert details['cash'] == '900000.00'
            assert details['positions'][0]['risk_at_stop'] == '5000.00'
            sell = {'request_id':str(uuid4()), 'symbol':'BBCA', 'side':'SELL', 'quantity':100, 'reference_price':'1100', 'liquid_shares':1000}
            assert owner.post(endpoint, headers=headers, json=sell).status_code == 201
            assert owner.get(f'/api/v1/paper/accounts/{account_id}').json()['data']['cash'] == '1010000.00'
            history = owner.get(endpoint).json()['data']
            assert len(history) == 2 and history[0]['realized_pnl'] == '10000.00'
            assert owner.get('/api/v1/notifications').json()['meta']['unread_count'] == 2
    finally:
        with engine.begin() as connection:
            if account_id is not None:
                connection.execute(text('DELETE FROM paper_order WHERE account_id=:id'), {'id': account_id})
                connection.execute(text('DELETE FROM paper_position WHERE account_id=:id'), {'id': account_id})
                connection.execute(text('DELETE FROM paper_account WHERE id=:id'), {'id': account_id})
            for email in emails:
                connection.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email': email})

def test_paper_risk_engine_accounts_for_fees_and_slippage():
    from decimal import Decimal
    from app.modules.paper.schema import PaperOrderInput
    from app.modules.risk.engine import RiskError, validate_paper_buy, validate_paper_order
    account = {'cash': Decimal('1000000'), 'lot_size':100, 'slippage':Decimal('0.001'), 'sell_fee':Decimal('0.0025'), 'risk_fraction':Decimal('0.01'), 'max_portfolio_risk':Decimal('0.02'), 'max_allocation':Decimal('0.2'), 'max_positions':5}
    order = PaperOrderInput(request_id=uuid4(), symbol='BBCA', side='BUY', quantity=100, reference_price='1000', stop_price='950', liquid_shares=1000)
    summary = {'count':0, 'total_cost':Decimal('0'), 'total_risk':Decimal('0')}
    validate_paper_order(account, order)
    assert validate_paper_buy(account, order, 0, summary, Decimal('100250.15')) == Decimal('5582.41')
    with pytest.raises(RiskError):
        validate_paper_buy({**account, 'max_allocation':Decimal('0.05')}, order, 0, summary, Decimal('100250.15'))
    with pytest.raises(RiskError):
        validate_paper_buy(account, order, 0, {**summary, 'total_risk':Decimal('19000')}, Decimal('100250.15'))

@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Memerlukan database test khusus')
def test_paper_concurrent_orders_obey_position_limit():
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from app.core.security import hash_token
    from app.db.connection import get_engine
    from app.main import app
    from app.modules.auth import repository
    engine = get_engine()
    email = f'paper-race-{secrets.token_hex(8)}@example.invalid'
    token = secrets.token_urlsafe(32)
    account_id = None
    headers = {'Origin': 'http://localhost:5173'}
    try:
        repository.create_user(email, 'test-only')
        user = repository.find_user(email)
        repository.create_session(hash_token(token), user['id'], datetime.now(timezone.utc) + timedelta(hours=1))
        with TestClient(app) as client:
            client.cookies.set('newbiestock_session', token)
            account = {'name':'Race', 'initial_cash':'1000000', 'buy_fee':'0', 'sell_fee':'0', 'slippage':'0', 'risk_fraction':'0.05', 'max_portfolio_risk':'0.1', 'max_allocation':'0.5', 'lot_size':100, 'max_positions':1}
            account_id = client.post('/api/v1/paper/accounts', headers=headers, json=account).json()['data']['id']
        barrier = Barrier(2)
        def place(symbol):
            with TestClient(app) as client:
                client.cookies.set('newbiestock_session', token)
                order = {'request_id':str(uuid4()), 'symbol':symbol, 'side':'BUY', 'quantity':100, 'reference_price':'1000', 'stop_price':'900', 'liquid_shares':1000}
                barrier.wait(timeout=10)
                return client.post(f'/api/v1/paper/accounts/{account_id}/orders', headers=headers, json=order).status_code
        with ThreadPoolExecutor(max_workers=2) as executor:
            statuses = list(executor.map(place, ['BBCA', 'BBRI']))
        assert sorted(statuses) == [201, 422]
        with TestClient(app) as client:
            client.cookies.set('newbiestock_session', token)
            details = client.get(f'/api/v1/paper/accounts/{account_id}').json()['data']
            assert len(details['positions']) == 1 and details['cash'] == '900000.00'
    finally:
        with engine.begin() as connection:
            if account_id is not None:
                connection.execute(text('DELETE FROM paper_order WHERE account_id=:id'), {'id': account_id})
                connection.execute(text('DELETE FROM paper_position WHERE account_id=:id'), {'id': account_id})
                connection.execute(text('DELETE FROM paper_account WHERE id=:id'), {'id': account_id})
            connection.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email': email})
