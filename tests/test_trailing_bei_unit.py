"""Trailing source selection and ownership checks without a database."""
from contextlib import nullcontext
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.modules.market import position_trailing
from app.modules.market.trailing_schema import TrailingInput


@pytest.mark.parametrize('kind', ['paper', 'portfolio'])
@pytest.mark.parametrize('source', ['bei.public.eod', 'legacy-test'])
def test_trailing_uses_shared_bei_history_and_preserves_stop(monkeypatch, kind, source):
    queries = []
    bars = [dict(market_date=date(2026, 11, 27), high_price=Decimal(105),
                 low_price=Decimal(95), close_price=Decimal(100)) for _ in range(15)]

    class Result:
        def __init__(self, value): self.value = value
        def mappings(self): return self
        def first(self): return self.value
        def all(self): return self.value

    class Connection:
        def execute(self, query, params):
            sql = str(query)
            queries.append((sql, params))
            if 'SELECT quantity' in sql:
                return Result(dict(quantity=100, cost_basis=Decimal(10000), stop_price=Decimal(80)))
            if 'SELECT * FROM position_trailing_state' in sql:
                return Result(dict(cycle_id='existing-cycle', peak_price=Decimal(125), stop_price=Decimal(130)))
            if 'SELECT' in sql: return Result(bars)
            return Result(None)

    connection = Connection()
    owned_calls = []
    def owned(conn, uid, account, lock=False):
        owned_calls.append((uid, account, lock))
        if uid != 7: raise HTTPException(404, 'Akun tidak ditemukan')

    module = __import__(f'app.modules.{kind}.repository', fromlist=['owned'])
    monkeypatch.setattr(module, 'owned', owned)
    monkeypatch.setattr(position_trailing, 'get_engine', lambda: SimpleNamespace(begin=lambda: nullcontext(connection)))
    def read_history(**filters):
        queries.append(('FORMULA bei.history.analysis', filters))
        return bars
    monkeypatch.setattr(position_trailing, 'read_history', read_history)
    result = position_trailing.update(7, kind, 8, 'BBCA', source, Decimal(100))
    assert owned_calls == [(7, 8, True)]
    assert result['cycle_id'] == 'existing-cycle'
    assert result['peak_price'] == '125'
    assert Decimal(result['trailing_stop']) == 130
    assert result['advisory_only'] is True
    history_sql, params = next((q, p) for q, p in queries if 'FORMULA bei.history.analysis' in q or 'FROM market_close' in q)
    assert ('FORMULA bei.history.analysis' in history_sql) == (source == 'bei.public.eod')
    assert params['source'] == source and params['symbol'] == 'BBCA'
    assert sum('INSERT INTO position_trailing_history' in q for q, _ in queries) == 1
    assert not any('UPDATE paper_position' in q for q, _ in queries)
    queries.clear()
    with pytest.raises(HTTPException) as exc:
        position_trailing.update(999, kind, 8, 'BBCA', source, Decimal(100))
    assert exc.value.status_code == 404 and queries == []


def test_trailing_default_source_is_bei():
    assert TrailingInput(peak_price='125').source == 'bei.public.eod'
