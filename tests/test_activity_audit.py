"""Activity capture and audit filtering without production database access."""
import json
from contextlib import contextmanager
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient

from app.core import activity_audit as audit


@pytest.fixture
def capture(monkeypatch):
    records = []
    monkeypatch.setattr(audit, 'current_user', lambda token: {'id': 7} if token == 'valid' else None)
    monkeypatch.setattr(audit, 'record_activity', lambda actor, details: records.append((actor, details)))
    app = FastAPI()
    app.add_middleware(audit.ActivityAuditMiddleware)

    @app.get('/api/v1/stocks/{symbol}/prices')
    def prices(symbol: str):
        return {'data': [symbol]}

    @app.post('/api/v1/market/sync')
    def sync():
        return {'data': {'count': 2}}

    @app.delete('/api/v1/portfolios/{portfolio_id}')
    def denied(portfolio_id: int):
        raise HTTPException(403, 'Permission denied')

    @app.post('/api/v1/auth/login')
    def login(request: Request):
        request.state.audit_login_actor_id = 12
        return {'data': {'id': 12}}

    @app.post('/api/v1/auth/logout')
    def logout():
        # The actor must already be captured when the handler removes its session.
        monkeypatch.setattr(audit, 'current_user', lambda token: None)
        return {'data': {'status': 'logged_out'}}

    @app.get('/api/v1/system/audit')
    def listing():
        return {'data': []}

    @app.get('/api/v1/health')
    def health():
        return {'status': 'ok'}

    @app.get('/api/v1/auth/profile')
    def profile():
        return {'data': {'id': 7}}

    @app.get('/api/v1/broken')
    def broken():
        raise RuntimeError('sensitive database error')

    return TestClient(app, raise_server_exceptions=False), records


def test_authenticated_read_uses_route_template_and_omits_secrets(capture):
    client, records = capture
    client.cookies.set('newbiestock_session', 'valid')
    result = client.get('/api/v1/stocks/SECRET/prices?token=private&user_id=999',
                        headers={'Authorization': 'Bearer private'})
    assert result.status_code == 200
    actor, details = records.pop()
    assert actor == 7
    assert details['path'] == '/api/v1/stocks/{symbol}/prices'
    assert details['category'] == 'read'
    assert details['status_code'] == 200 and details['outcome'] == 'success'
    assert details['duration_ms'] >= 0
    stored = json.dumps(details)
    assert all(secret not in stored for secret in ['SECRET', 'private', '999', 'Authorization'])


def test_sync_metadata_and_anonymous_denied_operations(capture):
    client, records = capture
    assert client.post('/api/v1/market/sync', json={'password': 'do-not-store'}).status_code == 200
    assert records[-1][0] is None
    assert records[-1][1]['category'] == 'process'
    assert 'do-not-store' not in json.dumps(records)
    assert client.delete('/api/v1/portfolios/555').status_code == 403
    assert records[-1][0] is None
    assert records[-1][1]['category'] == 'delete'
    assert records[-1][1]['resource_ids'] == {'portfolio_id': 555}
    assert records[-1][1]['outcome'] == 'failure'
    assert records[-1][1]['status_code'] == 403
    assert '555' not in json.dumps(records)


def test_login_identity_is_trusted_and_logout_survives_session_deletion(capture):
    client, records = capture
    assert client.post('/api/v1/auth/login', json={'user_id': 888, 'password': 'private'}).status_code == 200
    assert records[-1][0] == 12
    client.cookies.set('newbiestock_session', 'valid')
    assert client.post('/api/v1/auth/logout').status_code == 200
    assert records[-1][0] == 7
    assert records[-1][1]['category'] == 'access'


def test_self_reads_and_probes_excluded_but_profile_included(capture):
    client, records = capture
    client.get('/api/v1/system/audit')
    client.get('/api/v1/health')
    client.options('/api/v1/market/sync')
    assert not records
    client.get('/api/v1/auth/profile')
    assert records[-1][1]['category'] == 'access'


def test_resource_identifiers_drop_sessions_tokens_and_invalid_numbers():
    assert audit.resource_identifiers({
        'user_id': '14', 'transaction_id': 88, 'session_id': '123',
        'token': 'secret', 'symbol': 'SECRET', 'id': True,
        'portfolio_id': 'NaN', 'entry_id': str(2 ** 80),
    }) == {'user_id': 14, 'transaction_id': 88}


def test_failure_and_unknown_path_are_sanitized(capture):
    client, records = capture
    assert client.get('/api/v1/broken').status_code == 500
    assert records[-1][1]['status_code'] == 500
    assert client.get('/api/v1/unknown/private-secret').status_code == 404
    assert records[-1][1]['path'] == '/api/v1/{unmatched}'
    assert 'private-secret' not in json.dumps(records)


def test_audit_write_failure_preserves_success_and_logs_no_payload(capture, monkeypatch, caplog):
    client, records = capture
    def fail(*args):
        raise RuntimeError('password=private')
    monkeypatch.setattr(audit, 'record_activity', fail)
    assert client.post('/api/v1/market/sync', json={'password': 'private'}).status_code == 200
    assert 'Activity audit write failed' in caplog.text
    assert 'private' not in caplog.text


def test_list_count_share_bound_filters_and_existing_contract(monkeypatch):
    from app.modules.admin import repository
    executions = []
    class Result:
        def mappings(self): return self
        def all(self): return [{'id': 1, 'action': 'request_activity'}]
        def scalar_one(self): return 3
    class Connection:
        def execute(self, statement, params):
            executions.append((str(statement), params))
            return Result()
    @contextmanager
    def connect():
        yield Connection()
    monkeypatch.setattr(repository, 'get_engine', lambda: SimpleNamespace(connect=connect))
    search = "%' OR 1=1 --"
    assert repository.list_audit(10, 20, 'read', 'failure', search) == [{'id': 1, 'action': 'request_activity'}]
    assert repository.count_audit('read', 'failure', search) == 3
    first, second = executions
    assert search not in first[0] and search not in second[0]
    assert first[1]['category'] == second[1]['category'] == 'read'
    assert first[1]['outcome'] == second[1]['outcome'] == 'failure'
    assert first[1]['search'] == second[1]['search']
    assert '\\%' in first[1]['search']
    assert first[0].split('WHERE', 1)[1].split(' ORDER BY', 1)[0] == second[0].split('WHERE', 1)[1]


def test_audit_api_requires_permission_and_supports_optional_total(monkeypatch):
    from app.modules.admin import route
    app = FastAPI()
    app.include_router(route.router)
    def forbidden(*args): raise HTTPException(403, 'Forbidden')
    monkeypatch.setattr(route.service, 'authorize', forbidden)
    monkeypatch.setattr(route.repository, 'list_audit', lambda *args, **kwargs: pytest.fail('Unauthorized query'))
    with TestClient(app) as client:
        assert client.get('/api/v1/system/audit?include_total=true').status_code == 403
        monkeypatch.setattr(route.service, 'authorize', lambda *args: 7)
        monkeypatch.setattr(route.repository, 'list_audit', lambda *args, **kwargs: [])
        monkeypatch.setattr(route.repository, 'count_audit', lambda **kwargs: 0)
        result = client.get('/api/v1/system/audit?category=read&outcome=failure&search=test&include_total=true&limit=10')
        assert result.status_code == 200 and result.json()['meta']['total'] == 0
        assert 'total' not in client.get('/api/v1/system/audit').json()['meta']
        assert client.get('/api/v1/system/audit?category=unknown').status_code == 422
        for method in ['GET', 'POST', 'PUT', 'UPDATE', 'DELETE']:
            assert client.get('/api/v1/system/audit?method=' + method).status_code == 200
        assert client.get('/api/v1/system/audit?method=invalid').status_code == 422
        assert client.get('/api/v1/system/audit?search=' + 'x' * 101).status_code == 422
