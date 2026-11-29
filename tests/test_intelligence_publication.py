"""Mocked publication permission, fixed source/date and concurrency lock checks."""
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from app.main import app
from app.modules.admin import service as admin_service
from app.modules.market import intelligence_publication as publication


def test_publication_endpoint_rejects_missing_origin_and_permissions(monkeypatch):
    calls = []
    monkeypatch.setattr(publication, 'publish_current_bei', lambda: calls.append(True) or {})
    monkeypatch.setattr(admin_service.auth_service, 'current_user', lambda token: None)
    client = TestClient(app)
    endpoint = '/api/v1/market-intelligence/publish'
    headers = {'Origin': 'http://localhost:5173'}
    assert client.post(endpoint).status_code == 403
    assert client.post(endpoint, headers=headers).status_code == 401
    monkeypatch.setattr(admin_service.auth_service, 'current_user', lambda token: {'id': 9})
    monkeypatch.setattr(admin_service.auth_repository, 'account_permissions', lambda uid: ([], ['market.view']))
    assert client.post(endpoint, headers=headers).status_code == 403
    assert calls == []
    monkeypatch.setattr(admin_service.auth_repository, 'account_permissions', lambda uid: ([], ['role.manage']))
    assert client.post(endpoint, headers=headers).status_code == 200
    assert calls == [True]


@pytest.mark.parametrize('locked,failure,exists', [(False, False, False), (True, False, False), (True, True, False), (True, False, True)])
def test_publication_lock_and_cleanup(monkeypatch, locked, failure, exists):
    statements, calls = [], []
    class Result:
        def __init__(self, value): self.value = value
        def scalar(self): return self.value
    class Connection:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def execution_options(self, **kwargs): return self
        def execute(self, sql, params): statements.append(str(sql)); return Result(exists if 'SELECT EXISTS' in str(sql) else locked)
    class Engine:
        def connect(self): return Connection()
    monkeypatch.setattr(publication, 'get_engine', lambda: Engine())
    def publish(**kwargs):
        calls.append(kwargs)
        if failure: raise ValueError('failed computation')
        return [{'signal': 'BUY'}, {'signal': 'NO SIGNAL'}]
    monkeypatch.setattr(publication.intelligence, '_publish_daily', publish)
    if not locked:
        with pytest.raises(HTTPException) as error: publication.publish_current_bei()
        assert error.value.status_code == 409
        assert calls == []
    elif exists:
        with pytest.raises(HTTPException) as error: publication.publish_current_bei()
        assert error.value.status_code == 409
        assert calls == []
        assert 'pg_advisory_unlock' in statements[-1]
    elif failure:
        with pytest.raises(ValueError): publication.publish_current_bei()
        assert 'pg_advisory_unlock' in statements[-1]
    else:
        result = publication.publish_current_bei()
        assert result['total'] == 2
        assert result['counts']['BUY'] == 1
        assert calls[0]['sources'] == ['bei.public.eod']
        assert calls[0]['signal_date'] == result['signal_date']
        assert 'pg_advisory_unlock' in statements[-1]
