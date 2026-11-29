"""Uji transaksi, idempotensi, dan isolasi dua pengguna pada database test."""
import os
import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Memerlukan database test khusus')
def test_portfolio_transactions_are_isolated_and_reconcilable():
    from app.core.security import hash_token
    from app.db.connection import get_engine
    from app.main import app
    from app.modules.auth import repository
    engine = get_engine()
    emails = [f'port-{secrets.token_hex(8)}@example.invalid' for _ in range(2)]
    tokens = [secrets.token_urlsafe(32) for _ in range(2)]
    user_ids, portfolio_id = [], None
    source = f'valuation-{secrets.token_hex(8)}'
    headers = {'Origin': 'http://localhost:5173'}
    try:
        for email, token in zip(emails, tokens):
            repository.create_user(email, 'test-only')
            user = repository.find_user(email)
            user_ids.append(user['id'])
            repository.create_session(hash_token(token), user['id'], datetime.now(timezone.utc) + timedelta(hours=1))
        with TestClient(app) as one, TestClient(app) as two:
            assert one.get('/api/v1/portfolios').status_code == 401
            one.cookies.set('newbiestock_session', tokens[0]); two.cookies.set('newbiestock_session', tokens[1])
            assert one.get('/api/v1/notification-settings').json()['data']['in_app_enabled'] is False
            assert one.put('/api/v1/notification-settings', json={'in_app_enabled':True}).status_code == 403
            assert one.put('/api/v1/notification-settings', headers=headers, json={'in_app_enabled':True}).status_code == 200
            assert two.get('/api/v1/notification-settings').json()['data']['in_app_enabled'] is False
            result = one.post('/api/v1/portfolios', headers=headers, json={'name': 'Utama', 'opening_cash': '100000.00'})
            assert result.status_code == 201
            portfolio_id = result.json()['data']['id']
            assert two.get(f'/api/v1/portfolios/{portfolio_id}').status_code == 404
            assert two.get('/api/v1/portfolios').json()['data'] == []
            payload = {'request_id': str(uuid4()), 'symbol': 'bbca', 'side': 'BUY', 'quantity': 100, 'price': '100.00', 'fee': '10.00'}
            endpoint = f'/api/v1/portfolios/{portfolio_id}/transactions'
            assert one.post(endpoint, json=payload).status_code == 403
            assert two.post(endpoint, headers=headers, json=payload).status_code == 404
            assert one.post(endpoint, headers=headers, json=payload).json()['data']['replayed'] is False
            assert one.post(endpoint, headers=headers, json=payload).json()['data']['replayed'] is True
            assert one.post(endpoint, headers=headers, json={**payload, 'quantity': 101}).status_code == 409
            assert one.post(endpoint, headers=headers, json={**payload, 'request_id': str(uuid4()), 'quantity': 10000}).status_code == 422
            assert one.post(endpoint, headers=headers, json={**payload, 'request_id': str(uuid4()), 'price': '999999999999999999.99', 'quantity': 1000000000}).status_code == 422
            sell = {'request_id': str(uuid4()), 'symbol': 'BBCA', 'side': 'SELL', 'quantity': 40, 'price': '150.00', 'fee': '6.00'}
            assert one.post(endpoint, headers=headers, json=sell).status_code == 201
            details = one.get(f'/api/v1/portfolios/{portfolio_id}').json()['data']
            assert details['cash'] == '95984.00'
            assert details['positions'] == [{'symbol': 'BBCA', 'quantity': 60, 'cost_basis': '6006.00'}]
            valuation_url = f'/api/v1/portfolios/{portfolio_id}/valuation'
            assert two.get(valuation_url, params={'source': source}).status_code == 404
            missing = one.get(valuation_url, params={'source': source}).json()['data']
            assert missing['complete'] is False and missing['estimated_equity'] is None
            with engine.begin() as connection:
                connection.execute(text("INSERT INTO market_close(symbol, market_date, close_price, source, source_timestamp, data_status) VALUES ('BBCA', '2025-01-02', 120, :source, now(), 'historical')"), {'source': source})
            valuation = one.get(valuation_url, params={'source': source}).json()['data']
            assert valuation['complete'] is True
            assert valuation['total_market_value'] == '7200.00'
            assert valuation['total_unrealized_pnl'] == '1194.00'
            assert valuation['estimated_equity'] == '103184.00'
            notifications = one.get('/api/v1/notifications').json()
            assert notifications['meta']['unread_count'] == 2
            notification_id = notifications['data'][0]['id']
            assert two.get('/api/v1/notifications').json()['data'] == []
            assert two.patch(f'/api/v1/notifications/{notification_id}/read', headers=headers).status_code == 404
            assert one.patch(f'/api/v1/notifications/{notification_id}/read').status_code == 403
            assert one.patch(f'/api/v1/notifications/{notification_id}/read', headers=headers).status_code == 200
            assert one.get('/api/v1/notifications').json()['meta']['unread_count'] == 1
            assert one.put('/api/v1/notification-settings', headers=headers, json={'in_app_enabled':False}).status_code == 200
            history = one.get(endpoint).json()['data']
            assert len(history) == 2 and history[0]['realized_pnl'] == '1990.00'
            assert [row['side'] for row in one.get(endpoint, params={'side': 'BUY'}).json()['data']] == ['BUY']
            assert [row['side'] for row in one.get(endpoint, params={'side': 'SELL'}).json()['data']] == ['SELL']
            assert one.get(endpoint, params={'side': 'BUY', 'offset': 1}).json()['data'] == []
            assert one.get(endpoint, params={'side': 'INVALID'}).status_code == 422
            assert one.post(endpoint, headers=headers, json={**sell, 'request_id': str(uuid4()), 'quantity': 61}).status_code == 422
            cash_endpoint = f'/api/v1/portfolios/{portfolio_id}/cash-entries'
            cash = {'request_id': str(uuid4()), 'direction': 'DEPOSIT', 'amount': '1000.00', 'note': 'tambahan'}
            assert two.post(cash_endpoint, headers=headers, json=cash).status_code == 404
            assert one.post(cash_endpoint, headers=headers, json=cash).json()['data']['replayed'] is False
            assert one.post(cash_endpoint, headers=headers, json=cash).json()['data']['replayed'] is True
            assert one.post(cash_endpoint, headers=headers, json={**cash, 'amount': '2000'}).status_code == 409
            assert one.post(cash_endpoint, headers=headers, json={'request_id': str(uuid4()), 'direction': 'WITHDRAW', 'amount': '500.00'}).status_code == 201
            assert one.post(cash_endpoint, headers=headers, json={'request_id': str(uuid4()), 'direction': 'WITHDRAW', 'amount': '999999999.00'}).status_code == 422
            assert one.get(f'/api/v1/portfolios/{portfolio_id}').json()['data']['cash'] == '96484.00'
            assert len(one.get(cash_endpoint).json()['data']) == 2
            assert len(one.get('/api/v1/notifications').json()['data']) == 2  # Opt-out mencegah notifikasi kas baru.
            delete_endpoint = f'/api/v1/portfolios/{portfolio_id}'
            assert two.delete(delete_endpoint, headers=headers).status_code == 404
            assert one.delete(delete_endpoint).status_code == 403
            assert len(one.get('/api/v1/portfolios').json()['data']) == 1
            assert one.delete(delete_endpoint, headers=headers).json()['data']['archived'] is True
            assert one.delete(delete_endpoint, headers=headers).status_code == 200
            assert one.get('/api/v1/portfolios').json()['data'] == []
            assert one.get(delete_endpoint).status_code == 404
            assert one.get('/api/v1/portfolios', params={'view': 'history'}).json()['data'] == []
            assert one.get('/api/v1/portfolios/wallet').json()['data'] == {'cash': '100500.00', 'capital': '100500.00'}
            assert one.post(endpoint, headers=headers, json={**payload, 'request_id': str(uuid4())}).status_code == 404
            assert one.post(cash_endpoint, headers=headers, json={**cash, 'request_id': str(uuid4())}).status_code == 404
            with engine.connect() as connection:
                assert connection.execute(text('SELECT count(*) FROM portfolio_transaction WHERE portfolio_id=:id'), {'id': portfolio_id}).scalar_one() == 0
                assert connection.execute(text('SELECT count(*) FROM portfolio_cash_entry WHERE portfolio_id=:id'), {'id': portfolio_id}).scalar_one() == 2
                assert connection.execute(text("SELECT count(*) FROM portfolio_audit WHERE portfolio_id=:id AND action='archive_portfolio'"), {'id': portfolio_id}).scalar_one() == 1
                assert connection.execute(text('SELECT cash FROM portfolio WHERE id=:id'), {'id': portfolio_id}).scalar_one() == 100500
            with engine.connect() as connection:
                assert connection.execute(text('SELECT count(*) FROM notification_setting_audit WHERE user_id=:id'), {'id':user_ids[0]}).scalar_one() == 2
            with engine.begin() as connection:
                connection.execute(text('DELETE FROM cfg_user_role WHERE user_id=:id'), {'id': user_ids[1]})
            assert two.get('/api/v1/portfolios').status_code == 403
    finally:
        with engine.begin() as connection:
            connection.execute(text('DELETE FROM market_close WHERE source=:source'), {'source': source})
            if portfolio_id is not None:
                connection.execute(text('DELETE FROM portfolio_audit WHERE portfolio_id=:id'), {'id': portfolio_id})
                connection.execute(text('DELETE FROM portfolio_cash_entry WHERE portfolio_id=:id'), {'id': portfolio_id})
                connection.execute(text('DELETE FROM portfolio_transaction WHERE portfolio_id=:id'), {'id': portfolio_id})
                connection.execute(text('DELETE FROM portfolio_position WHERE portfolio_id=:id'), {'id': portfolio_id})
                connection.execute(text('DELETE FROM portfolio WHERE id=:id'), {'id': portfolio_id})
            for email in emails:
                connection.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email': email})
