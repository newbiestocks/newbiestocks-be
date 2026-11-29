"""Operational coverage and provider status without a production DB or network."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient


def test_status_preserves_provider_success_with_no_imported_news(monkeypatch):
    from app.modules.system import repository
    domains = ['bei', 'ihsg', 'news', 'calendar', 'intelligence', 'fundamental']
    maintenance = {name: {'last_import_at': None, 'latest_date': None, 'has_data': False} for name in domains}
    maintenance['bei'] = {'last_import_at': '2026-11-29T07:00:00+00:00', 'latest_date': '2026-11-27', 'has_data': True}
    providers = [{'provider': 'gdelt', 'status': 'ok', 'last_attempt': '2026-11-29T08:00:00+00:00', 'last_success': '2026-11-29T08:00:00+00:00'}]
    statements = []
    checked_at = datetime(2026, 11, 29, 15, tzinfo=timezone(timedelta(hours=7)))

    def execute(query):
        statements.append(str(query))
        return SimpleNamespace(mappings=lambda: SimpleNamespace(one=lambda: {
            'checked_at': checked_at, 'maintenance': maintenance, 'providers': providers,
        }))

    @contextmanager
    def connect():
        yield SimpleNamespace(execute=execute)

    monkeypatch.setattr(repository, 'get_engine', lambda: SimpleNamespace(connect=connect))
    result = repository.data_status()
    assert result['checked_at'] == '2026-11-29T08:00:00+00:00'
    assert result['maintenance']['news']['has_data'] is False
    assert result['gdelt'] == providers[0]
    assert result['providers'] == providers
    assert result['latest_import']['market'] == maintenance['bei']['last_import_at']
    assert result['latest_import']['calendar'] is None
    assert result['latest_import']['fundamental'] is None
    assert result['latest_import']['news'] is None
    assert len(statements) == 1
    sql = statements[0]
    assert "source='yahoo.finance' AND symbol='^JKSE'" in sql
    assert 'COALESCE(scheduled_date' in sql
    assert "source_seen_at AT TIME ZONE 'Asia/Jakarta'" in sql
    assert "WHERE is_current AND source='bei.public.eod'" in sql


def test_status_requires_market_authorization_before_reading_inventory(monkeypatch):
    from app.modules.system import route
    app = FastAPI()
    app.include_router(route.router)
    reads = []

    def denied(token):
        raise HTTPException(403, 'Forbidden')

    monkeypatch.setattr(route, 'authorize', denied)
    monkeypatch.setattr(route.repository, 'data_status', lambda: reads.append(True))
    with TestClient(app) as client:
        assert client.get('/api/v1/system/data-status').status_code == 403
    assert reads == []
