"""Uji sesi dengan data sementara hanya pada database test."""
import os
import secrets
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

@pytest.fixture(autouse=True)
def reset_test_client_limit():
    # Isolasi rate limit klien simulasi agar tes dapat diulang.
    if os.environ.get("APP_ENV") == "test":
        from app.db.connection import get_engine
        from app.modules.auth.service import _attempt_hash
        key = _attempt_hash("client:testclient")
        with get_engine().begin() as connection:
            connection.execute(text("DELETE FROM auth_attempt WHERE client_hash=:key"), {"key": key})
    yield

@pytest.mark.skipif(os.environ.get("APP_ENV") != "test", reason="Memerlukan database test khusus")
def test_login_session_and_logout():
    from app.db.connection import get_engine
    from app.main import app
    from app.core.security import hash_password
    email = f"test-{secrets.token_hex(8)}@example.invalid"  # Identitas unik untuk tes ini.
    password = "password-test-aman-123"
    engine = get_engine()
    with engine.begin() as connection:
        user_id = connection.execute(text("INSERT INTO mst_user(email,password_hash) VALUES (:email,:password) RETURNING id"), {"email": email, "password": hash_password(password)}).scalar_one()
    try:
        with TestClient(app, base_url="http://localhost:5173") as client:
            assert client.get("/api/v1/auth/me").status_code == 401
            assert client.post("/api/v1/auth/login", json={"email": email, "password": password}).status_code == 403
            headers = {"Origin": "http://localhost:5173"}
            assert client.post("/api/v1/auth/login", headers=headers, json={"email": email, "password": "salah"}).status_code == 401
            result = client.post("/api/v1/auth/login", headers=headers, json={"email": email, "password": password})
            assert result.status_code == 200
            assert "HttpOnly" in result.headers["set-cookie"]
            assert client.get("/api/v1/auth/me").json()["data"]["email"] == email
            assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200
            assert client.get("/api/v1/auth/me").status_code == 401
    finally:
        with engine.begin() as connection:
            connection.execute(text("DELETE FROM mst_user WHERE id=:id"), {"id": user_id})  # Hanya hapus akun unik tes.

@pytest.mark.skipif(os.environ.get("APP_ENV") != "test", reason="Memerlukan database test khusus")
def test_registration():
    from app.db.connection import get_engine
    from app.main import app
    email = f"register-{secrets.token_hex(8)}@example.invalid"
    headers = {"Origin": "http://localhost:5173"}
    try:
        with TestClient(app, base_url="http://localhost:5173") as client:
            assert client.post("/api/v1/auth/register", headers=headers, json={"email": email, "password": "short"}).status_code == 422
            assert client.post("/api/v1/auth/register", headers=headers, json={"email": email, "password": "password-test-aman-123"}).status_code == 201
            assert client.post("/api/v1/auth/register", headers=headers, json={"email": email, "password": "password-test-aman-123"}).status_code == 409
    finally:
        with get_engine().begin() as connection:
            connection.execute(text("DELETE FROM mst_user WHERE email=:email"), {"email": email})

@pytest.mark.skipif(os.environ.get("APP_ENV") != "test", reason="Memerlukan database test khusus")
def test_favorites_are_scoped_and_require_permission():
    from datetime import datetime, timedelta, timezone
    from app.core.security import hash_token
    from app.db.connection import get_engine
    from app.main import app
    from app.modules.auth import repository
    engine = get_engine()
    emails = [f"scope-{secrets.token_hex(8)}@example.invalid" for _ in range(2)]
    tokens = [secrets.token_urlsafe(32) for _ in range(2)]
    user_ids = []
    try:
        for email, token in zip(emails, tokens):
            repository.create_user(email, "test-only")
            user = repository.find_user(email)
            user_ids.append(user['id'])
            repository.create_session(hash_token(token), user['id'], datetime.now(timezone.utc) + timedelta(hours=1))
        headers = {"Origin": "http://localhost:5173"}
        with TestClient(app, base_url="http://localhost:5173") as first, TestClient(app, base_url="http://localhost:5173") as second:
            assert first.get('/api/v1/favorites').status_code == 401
            first.cookies.set('newbiestock_session', tokens[0])
            second.cookies.set('newbiestock_session', tokens[1])
            assert first.get('/api/v1/auth/profile').json()['data']['email'] == emails[0]
            assert first.post('/api/v1/favorites', json={'symbol': 'bbca'}).status_code == 403
            assert first.post('/api/v1/favorites', headers=headers, json={'symbol': 'bbca'}).status_code == 201
            assert first.post('/api/v1/favorites', headers=headers, json={'symbol': 'BBCA'}).status_code == 409
            assert [x['symbol'] for x in first.get('/api/v1/favorites').json()['data']] == ['BBCA']
            assert second.get('/api/v1/favorites').json()['data'] == []
            assert second.delete('/api/v1/favorites/BBCA', headers=headers).status_code == 404
            with engine.begin() as connection:
                connection.execute(text('DELETE FROM cfg_user_role WHERE user_id=:id'), {'id': user_ids[1]})
            assert second.get('/api/v1/favorites').status_code == 403
            assert second.get('/api/v1/auth/profile').status_code == 403
            assert first.delete('/api/v1/favorites/BBCA', headers=headers).status_code == 200
    finally:
        with engine.begin() as connection:
            for email in emails:
                connection.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email': email})

@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Memerlukan database test khusus')
def test_change_password_revokes_other_sessions():
    from datetime import datetime, timedelta, timezone
    from app.core.security import hash_password, hash_token, verify_password
    from app.db.connection import get_engine
    from app.main import app
    from app.modules.auth import repository
    email = f'password-{secrets.token_hex(8)}@example.invalid'
    tokens = [secrets.token_urlsafe(32), secrets.token_urlsafe(32)]
    headers = {'Origin': 'http://localhost:5173'}
    engine = get_engine()
    try:
        repository.create_user(email, hash_password('password-lama'))
        user = repository.find_user(email)
        for token in tokens:
            repository.create_session(hash_token(token), user['id'], datetime.now(timezone.utc) + timedelta(hours=1))
        with TestClient(app) as current, TestClient(app) as other:
            payload = {'current_password': 'password-lama', 'new_password': 'password-baru'}
            assert current.post('/api/v1/auth/password/change', headers=headers, json=payload).status_code == 401
            current.cookies.set('newbiestock_session', tokens[0]); other.cookies.set('newbiestock_session', tokens[1])
            assert current.post('/api/v1/auth/password/change', json=payload).status_code == 403
            assert current.post('/api/v1/auth/password/change', headers=headers, json={**payload, 'current_password': 'salah'}).status_code == 400
            assert current.post('/api/v1/auth/password/change', headers=headers, json={**payload, 'new_password': 'password-lama'}).status_code == 422
            assert current.post('/api/v1/auth/password/change', headers=headers, json=payload).status_code == 200
            assert current.get('/api/v1/auth/me').status_code == 200
            assert other.get('/api/v1/auth/me').status_code == 401
            assert verify_password('password-baru', repository.find_user(email)['password_hash'])
    finally:
        with engine.begin() as connection:
            connection.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email': email})
