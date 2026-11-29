"""Model data inventory authorization and coverage contract, without a database."""
from contextlib import contextmanager
from types import SimpleNamespace

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient


def test_readiness_requires_model_permission_before_query(monkeypatch):
    from app.modules.models import route
    app = FastAPI()
    app.include_router(route.router)
    calls = []

    def forbidden(token):
        raise HTTPException(403, 'Forbidden')

    monkeypatch.setattr(route.service, 'authorize', forbidden)
    monkeypatch.setattr(route.repository, 'data_readiness', lambda: calls.append('query'))
    with TestClient(app) as client:
        assert client.get('/api/v1/models/readiness').status_code == 403
    assert calls == []


def test_readiness_route_precedes_numeric_model_lookup(monkeypatch):
    from app.modules.models import route
    app = FastAPI()
    app.include_router(route.router)
    tokens = []
    monkeypatch.setattr(route.service, 'authorize', lambda token: tokens.append(token))
    monkeypatch.setattr(route.repository, 'data_readiness', lambda: {'models': {'rows': 0}})

    def wrong_route(_model_id):
        raise AssertionError('readiness must not use a model ID lookup')

    monkeypatch.setattr(route.repository, 'get_model', wrong_route)
    with TestClient(app) as client:
        client.cookies.set('newbiestock_session', 'session-test-value')
        result = client.get('/api/v1/models/readiness')
    assert result.status_code == 200
    assert result.json() == {'data': {'models': {'rows': 0}}}
    assert tokens == ['session-test-value']


def test_inventory_keeps_bei_and_current_training_coverage_separate(monkeypatch):
    from app.modules.models import repository
    statements = []
    counts = {
        'bei_rows': 2000, 'bei_sessions': 200, 'bei_symbols': 10,
        'bei_symbols_with_min_sessions': 8,
        'ihsg_rows': 241, 'ihsg_sessions': 241,
        'training_symbols_with_min_sessions': 0,
        'news_rows': 12, 'calendar_rows': 24, 'fundamental_rows': 0, 'model_rows': 0,
    }

    def execute(query, parameters):
        statements.append((str(query), parameters))
        return SimpleNamespace(mappings=lambda: SimpleNamespace(one=lambda: counts))

    @contextmanager
    def connect():
        yield SimpleNamespace(execute=execute)

    monkeypatch.setattr(repository, 'get_engine', lambda: SimpleNamespace(connect=connect))
    result = repository.data_readiness()
    assert result['bei']['symbols_with_min_sessions'] == 8
    assert result['training_stocks']['symbols_with_min_sessions'] == 0
    assert result['bei']['min_sessions'] == result['training_stocks']['min_sessions'] == 125
    assert result['ihsg'] == {'rows': 241, 'sessions': 241}
    assert result['models'] == {'rows': 0}
    assert not any(result[key] for key in (
        'bei_training_connected', 'news_training_connected', 'calendar_training_connected'
    ))
    assert len(statements) == 1
    sql, parameters = statements[0]
    assert parameters == {'minimum': 125}
    assert "WHERE symbol<>'^JKSE'" in sql
    assert 'GROUP BY symbol,source' in sql
    assert 'count(DISTINCT market_date)' in sql
    assert 'INSERT ' not in sql and 'UPDATE ' not in sql and 'DELETE ' not in sql
