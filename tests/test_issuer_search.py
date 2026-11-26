import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text


def test_issuer_route_auth_and_search(monkeypatch):
    from app.main import app
    from app.modules.market import route
    client = TestClient(app)
    assert client.get('/api/v1/market/issuers').status_code == 401
    monkeypatch.setattr(route.service, 'authorize', lambda _: 1)
    calls = []
    monkeypatch.setattr(route.repository, 'issuers', lambda limit, offset, query: calls.append((limit, offset, query)) or [{'symbol': 'TLKM', 'issuer_name': 'TELKOM'}])
    response = client.get('/api/v1/market/issuers', params={'q': ' telkom ', 'limit': 20, 'offset': 20})
    assert response.status_code == 200 and response.json()['data'][0]['symbol'] == 'TLKM'
    assert response.json()['meta']['source'] == 'bei.issuer.master'
    assert calls == [(20, 20, 'TELKOM')]


@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Requires isolated test database')
def test_issuer_search_uses_active_master_not_candle_table():
    from app.db.connection import get_engine
    from app.modules.market.repository import issuers
    engine = get_engine()
    suffix = uuid4().hex[:8].upper()
    active, inactive = 'A' + suffix, 'Z' + suffix
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO idx_issuer_universe(symbol,issuer_name,is_active) VALUES (:a,:name,true),(:i,:name,false)"),
                     {'a': active, 'i': inactive, 'name': 'Unique Company ' + suffix})
    try:
        assert [r['symbol'] for r in issuers(20, 0, active)] == [active]
        assert [r['symbol'] for r in issuers(20, 0, suffix)] == [active]
        assert issuers(20, 0, inactive) == []
    finally:
        with engine.begin() as conn:
            conn.execute(text('DELETE FROM idx_issuer_universe WHERE symbol IN (:a,:i)'), {'a': active, 'i': inactive})
