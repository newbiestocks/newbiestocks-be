import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from app.main import app
from app.modules.news import ingestion
from app.modules.auth import service as auth_service, repository as auth_repository


def test_sync_endpoint_checks_origin_news_and_admin_permissions(monkeypatch):
    calls=[]
    monkeypatch.setattr(ingestion, 'fetch_latest', lambda actor: calls.append(actor) or {'inserted':2})
    monkeypatch.setattr(auth_service, 'current_user', lambda token: None)
    client=TestClient(app)
    headers={'Origin':'http://localhost:5173'}
    assert client.post('/api/v1/news/sync').status_code == 403
    assert client.post('/api/v1/news/sync',headers=headers).status_code == 401
    monkeypatch.setattr(auth_service, 'current_user', lambda token: {'id':7})
    for permissions in [['news.view'],['role.manage']]:
        monkeypatch.setattr(auth_repository, 'account_permissions', lambda uid: ([],permissions))
        assert client.post('/api/v1/news/sync',headers=headers).status_code == 403
    assert not calls
    monkeypatch.setattr(auth_repository, 'account_permissions', lambda uid: ([],['news.view','role.manage']))
    assert client.post('/api/v1/news/sync',headers=headers,json={'feed':'https://untrusted.invalid'}).status_code == 200
    assert calls == [7]  # HTTP payload cannot choose provider URLs.


@pytest.mark.parametrize('claimed,failures', [(False,0),(True,0),(True,1),(True,2)])
def test_sync_cooldown_partial_success_and_failure(monkeypatch,claimed,failures):
    statements=[]; fetched=[]
    class Connection:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def execute(self,sql,params=None):statements.append(str(sql));return self
        def first(self):return ('news.manual',) if claimed else None
    class Engine:
        def begin(self):return Connection()
    monkeypatch.setattr(ingestion,'get_engine',lambda:Engine())
    monkeypatch.setattr(ingestion,'configured_feeds',lambda:['first','second'])
    def fetch(url):
        fetched.append(url)
        if len(fetched)<=failures:raise ValueError('private provider error')
        return 3,4,'rss.test'
    monkeypatch.setattr(ingestion,'sync_feed',fetch)
    if not claimed or failures==2:
        with pytest.raises(HTTPException) as error:ingestion.fetch_latest(7)
        assert error.value.status_code == (429 if not claimed else 503)
        assert 'private' not in str(error.value.detail)
    else:
        result=ingestion.fetch_latest(7)
        assert result['successful_sources']==2-failures
        assert result['failed_sources']==failures
        assert result['inserted']==3*(2-failures)
    assert "interval '5 minutes'" in statements[0]
    assert len(fetched)==(2 if claimed else 0)
    if claimed:assert 'UPDATE provider_sync' in statements[-1]
