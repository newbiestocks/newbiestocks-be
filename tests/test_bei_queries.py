"""Shared BEI query filters, safe parameters, bounds, and consumer compatibility."""
from datetime import date, datetime, timezone
from decimal import Decimal
from importlib import import_module
FORMULAS = import_module('migrations.versions.039_shared_formulas').FORMULAS
import pytest
from app.modules.market import bei_queries, bei_eod_repository, repository


def test_history_filters_are_bound_and_keep_import_cutoff():
    cutoff = datetime(2026, 11, 29, tzinfo=timezone.utc)
    symbol = "BBCA'; DROP TABLE bei_eod_summary; --"
    name, params, limit, offset = bei_queries.history_request(symbol=symbol, start=date(2026, 1, 2), end=date(2026, 11, 27), available_by=cutoff, projection='analysis', limit=250)
    sql = FORMULAS[name]
    assert symbol not in str(sql)
    assert params['symbol'] == symbol
    assert params['source'] == 'bei.public.eod'
    assert params['available_by'] == cutoff
    assert 'fetched_at<=:available_by' in str(sql)
    assert 'bei_price_history' in str(sql)
    assert 'market_date DESC,id DESC' in str(sql)


@pytest.mark.parametrize('override', [{'limit': 0}, {'limit': 501}, {'limit': True}, {'offset': -1}, {'projection': 'user-input'}, {'start': date(2026, 2, 1), 'end': date(2026, 1, 1)}])
def test_invalid_query_bounds_are_rejected(override):
    with pytest.raises(ValueError): bei_queries.history_request(**override)


def test_analysis_and_market_page_use_the_same_query_entry_point(monkeypatch):
    calls = []
    row = {'symbol': 'BBCA', 'market_date': date(2026, 11, 27), 'open_price': Decimal('100.000000'),
           'high_price': Decimal('110'), 'low_price': Decimal('90'), 'close_price': Decimal('105'),
           'change_value': Decimal('5'), 'volume': Decimal('1000'), 'transaction_value': Decimal('105000'),
           'frequency': 10, 'source': 'bei.public.eod', 'fetched_at': None}
    def read(**filters): calls.append(filters); return [dict(row)]
    monkeypatch.setattr(bei_eod_repository, 'read_history', read)
    monkeypatch.setattr(bei_queries, 'read_history', read)
    page = bei_eod_repository.list_summaries('BBCA', date(2026, 1, 2), date(2026, 11, 27), 100, 0)
    assert page[0]['open_price'] == '100.000000'
    assert page[0]['close_price'] == '105'
    assert page[0]['frequency'] == 10
    cutoff = datetime(2026, 11, 29, tzinfo=timezone.utc)
    repository.recent_bei_eod_closes('BBCA', 'bei.public.eod', 250, date(2026, 11, 27), cutoff)
    assert calls[-1]['projection'] == 'analysis'
    assert calls[-1]['available_by'] == cutoff
    assert calls[0]['symbol'] == calls[1]['symbol'] == 'BBCA'


def test_market_read_delegates_to_global_formula_without_creating_storage(monkeypatch):
    from contextlib import nullcontext
    from types import SimpleNamespace
    calls = []
    def execute(connection, name, params, **kwargs):
        calls.append((name, params, kwargs))
        return [{'symbol': 'BBCA'}]
    monkeypatch.setattr(bei_queries, 'get_engine', lambda: SimpleNamespace(connect=lambda: nullcontext(object())))
    monkeypatch.setattr(bei_queries, 'execute_formula', execute)
    assert bei_queries.read_history(symbol='BBCA') == [{'symbol': 'BBCA'}]
    assert calls[0][0] == 'bei.history.summary'
    assert calls[0][1]['symbol'] == 'BBCA'
    assert calls[0][2] == {'limit': 100, 'offset': 0}


def test_single_day_filter_keeps_both_date_bounds_and_summary_order():
    name, params, limit, offset = bei_queries.history_request(start=date(2026,11,27),end=date(2026,11,27))
    sql = FORMULAS[name]
    assert params['start'] == params['end'] == date(2026,11,27)
    assert 'market_date>=:start' in sql and 'market_date<=:end' in sql
    assert sql.endswith('ORDER BY market_date DESC,symbol')
