"""Source filtering contracts without a live database."""
from datetime import date
from fastapi.testclient import TestClient
from app.main import app
from app.modules.market import intelligence_route, intelligence


def test_signals_accept_source_without_changing_old_callers(monkeypatch):
    calls = []
    monkeypatch.setattr(intelligence_route.service, 'authorize', lambda token: 1)
    def read(*args, **kwargs):
        calls.append((args, kwargs))
        return []
    monkeypatch.setattr(intelligence, 'list_signals', read)
    client = TestClient(app)
    assert client.get('/api/v1/market-intelligence/signals?source=bei.public.eod&limit=10&offset=20').status_code == 200
    assert calls[-1][0][2:] == (11, 20)
    assert calls[-1][1]['source'] == 'bei.public.eod'
    assert client.get('/api/v1/market-intelligence/signals').status_code == 200
    assert calls[-1][1]['source'] is None


def test_signals_optional_total_matches_requested_filters_and_empty_pages(monkeypatch):
    calls = []
    monkeypatch.setattr(intelligence_route.service, 'authorize', lambda token: 1)
    monkeypatch.setattr(intelligence, 'list_signals', lambda *args, **kwargs: [])
    monkeypatch.setattr(intelligence, 'count_signals', lambda *args, **kwargs: calls.append((args, kwargs)) or 158)
    client = TestClient(app)
    response = client.get('/api/v1/market-intelligence/signals?source=bei.public.eod&latest=true&signal=BUY&include_total=true&offset=999')
    assert response.status_code == 200
    assert response.json()['data'] == []
    assert response.json()['meta']['total'] == 158
    assert calls == [((None, 'BUY'), {'source': 'bei.public.eod', 'latest': True})]
    response = client.get('/api/v1/market-intelligence/signals')
    assert 'total' not in response.json()['meta']
    assert len(calls) == 1


def test_coverage_forwards_source_and_date(monkeypatch):
    calls = []
    monkeypatch.setattr(intelligence_route.service, 'authorize', lambda token: 1)
    monkeypatch.setattr(intelligence, 'market_coverage', lambda *args: calls.append(args) or {})
    response = TestClient(app).get('/api/v1/market-intelligence/coverage?source=bei.public.eod&signal_date=2026-11-26')
    assert response.status_code == 200
    assert calls == [(date(2026, 11, 26), 'bei.public.eod')]


def test_filtered_coverage_reads_use_global_formulas_with_source_binding(monkeypatch):
    from collections import defaultdict
    from contextlib import nullcontext
    from types import SimpleNamespace
    from importlib import import_module
    calls=[]
    def execute(connection,name,params,**kwargs):
        calls.append((name,params))
        return [defaultdict(int)] if name.endswith('totals') else []
    monkeypatch.setattr(intelligence,'get_engine',lambda:SimpleNamespace(connect=lambda:nullcontext(object())))
    monkeypatch.setattr(intelligence,'execute_formula',execute)
    intelligence.market_coverage(source='bei.public.eod')
    assert [n for n,p in calls] == ['market.coverage.totals','market.coverage.sources']
    assert all(p['source']=='bei.public.eod' for n,p in calls)
    seeds=import_module('migrations.versions.039_shared_formulas').FORMULAS
    assert seeds[calls[0][0]].count('source=:source')==3
    assert seeds[calls[1][0]].count('source=:source')==2


def test_latest_signals_and_count_share_named_formula_and_legacy_date_params(monkeypatch):
    from contextlib import nullcontext
    from types import SimpleNamespace
    from app.db import formula
    calls = []
    def execute(connection, name, params, **kwargs):
        calls.append((name, params, kwargs))
        return 945 if kwargs.get('count') else []
    monkeypatch.setattr(formula, 'execute_formula', execute)
    monkeypatch.setattr(intelligence, 'get_engine', lambda: SimpleNamespace(connect=lambda: nullcontext(object())))
    intelligence.list_signals(source='bei.public.eod', latest=True)
    assert calls[-1][0] == 'market.signals'
    assert calls[-1][1]['latest'] is True
    assert calls[-1][1]['source'] == 'bei.public.eod'
    intelligence.list_signals(signal_date=date(2026, 11, 27), source='bei.public.eod')
    assert calls[-1][1]['latest'] is False
    assert calls[-1][1]['signal_date'] == date(2026, 11, 27)
    intelligence.count_signals(signal='BUY', source='bei.public.eod', latest=True)
    assert calls[-1][0] == 'market.signals'
    assert calls[-1][1]['signal'] == 'BUY'
    assert calls[-1][2] == {'count': True}
