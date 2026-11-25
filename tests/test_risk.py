"""Uji batas kalkulator risiko dan otorisasinya."""
import os
import secrets
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Memerlukan database test khusus')
def test_position_size_and_permission():
    from app.core.security import hash_token
    from app.db.connection import get_engine
    from app.main import app
    from app.modules.auth import repository
    email = f'risk-{secrets.token_hex(8)}@example.invalid'
    token = secrets.token_urlsafe(32)
    engine = get_engine()
    headers = {'Origin': 'http://localhost:5173'}
    data = {'equity':'1000000', 'cash':'500000', 'entry':'1000', 'stop':'900', 'risk_fraction':'0.01', 'max_allocation_fraction':'0.20', 'buy_fee_fraction':'0', 'sell_fee_fraction':'0', 'slippage_fraction':'0', 'lot_size':100, 'max_liquid_shares':1000}
    try:
        repository.create_user(email, 'test-only')
        user = repository.find_user(email)
        repository.create_session(hash_token(token), user['id'], datetime.now(timezone.utc) + timedelta(hours=1))
        with TestClient(app) as client:
            assert client.post('/api/v1/risk/position-size', headers=headers, json=data).status_code == 401
            client.cookies.set('newbiestock_session', token)
            assert client.post('/api/v1/risk/position-size', json=data).status_code == 403
            response = client.post('/api/v1/risk/position-size', headers=headers, json=data)
            assert response.status_code == 200
            result = response.json()['data']
            assert result['lots'] == 1 and result['shares'] == 100
            assert result['estimated_loss_at_stop'] == '10000.00'
            assert result['limiting_factors'] == ['risk']
            assert client.post('/api/v1/risk/position-size', headers=headers, json={**data, 'stop':'1000'}).status_code == 422
            zero = client.post('/api/v1/risk/position-size', headers=headers, json={**data, 'cash':'0'}).json()['data']
            assert zero['lots'] == 0 and 'cash' in zero['limiting_factors']
            with engine.begin() as conn:
                conn.execute(text('DELETE FROM cfg_user_role WHERE user_id=:id'), {'id': user['id']})
            assert client.post('/api/v1/risk/position-size', headers=headers, json=data).status_code == 403
    finally:
        with engine.begin() as conn:
            conn.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email': email})
