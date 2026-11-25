"""Uji WebSocket notifikasi: origin, sesi, permission dan pencabutan."""
import os
import secrets
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
from sqlalchemy import text

@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Memerlukan database test khusus')
def test_notification_websocket_rechecks_session(monkeypatch):
    from app.core.security import hash_token
    from app.db.connection import get_engine
    from app.main import app
    from app.modules.auth import repository
    from app.modules.notification import socket
    engine = get_engine()
    email = f'ws-{secrets.token_hex(8)}@example.invalid'
    token = secrets.token_urlsafe(32)
    monkeypatch.setattr(socket, 'POLL_INTERVAL', 0.05)
    try:
        repository.create_user(email, 'test-only')
        user = repository.find_user(email)
        repository.create_session(hash_token(token), user['id'], datetime.now(timezone.utc) + timedelta(hours=1))
        with TestClient(app) as client:
            with pytest.raises(WebSocketDisconnect):
                with client.websocket_connect('/api/v1/ws/notifications', headers={'origin':'http://localhost:5173'}): pass
            client.cookies.set('newbiestock_session', token)
            with pytest.raises(WebSocketDisconnect):
                with client.websocket_connect('/api/v1/ws/notifications', headers={'origin':'https://not-allowed.invalid'}): pass
            with client.websocket_connect('/api/v1/ws/notifications', headers={'origin':'http://localhost:5173'}) as ws:
                assert ws.receive_json() == {'type':'changed'}
                with engine.begin() as connection:
                    connection.execute(text('DELETE FROM trx_user_session WHERE token_hash=:token'), {'token':hash_token(token)})
                with pytest.raises(WebSocketDisconnect) as closed:
                    ws.receive_json()
                assert closed.value.code == 4401
        assert socket.active_connections == 0
    finally:
        with engine.begin() as connection:
            connection.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email':email})
