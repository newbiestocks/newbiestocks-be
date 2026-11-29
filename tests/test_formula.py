"""Formula execution safeguards without mutating an application database."""
import importlib
from datetime import date

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.db.formula import CONTRACTS, execute_formula
from app.db.formula import validate_sql

SQL = importlib.import_module('migrations.versions.038_formula').SIGNALS_SQL
PARAMS = dict(signal_date=date(2026, 11, 29), source='bei.public.eod', latest=True, signal=None, symbol=None)


@pytest.mark.parametrize('name,sql', list(importlib.import_module('migrations.versions.039_shared_formulas').FORMULAS.items()))
def test_global_formula_seeds_keep_registered_parameter_contracts(name, sql):
    assert validate_sql(sql, name) == sql.strip()
    assert CONTRACTS[name]['columns']
    assert CONTRACTS[name]['max_limit'] >= 1


class Connection:
    def __init__(self, definition=None, fail=False, columns=None):
        self.calls = []
        self.definition = definition or dict(sql_text=SQL, scope='shared_market', enabled=True)
        self.fail = fail
        self.columns = columns if columns is not None else CONTRACTS['market.signals']['columns']
    def execute(self, sql, params=None):
        self.calls.append((str(sql), params))
        if self.fail and len(self.calls) == 4: raise SQLAlchemyError('private database error')
        return self
    def mappings(self): return self
    def first(self): return self.definition
    def keys(self): return self.columns
    def all(self): return []
    def scalar_one(self): return 945


def test_count_and_page_read_same_db_formula_with_bound_parameters():
    page = Connection()
    assert execute_formula(page, 'market.signals', PARAMS, limit=10, offset=940) == []
    assert page.calls[0][0] == 'SET TRANSACTION READ ONLY'
    assert '8000ms' in page.calls[1][0]
    assert page.calls[2][1] == {'name': 'market.signals'}
    sql, params = page.calls[3]
    assert SQL in sql and params['_formula_limit'] == 10 and params['_formula_offset'] == 940
    assert params['source'] == 'bei.public.eod'
    count = Connection()
    assert execute_formula(count, 'market.signals', PARAMS, count=True) == 945
    assert SQL in count.calls[3][0]
    assert 'SELECT count(*) FROM (' in count.calls[3][0]
    assert '_formula_limit' not in count.calls[3][1]


@pytest.mark.parametrize('changes', [
    {'enabled': False}, {'scope': 'personal'}, {'sql_text': 'DELETE FROM market_signal_current'},
    {'sql_text': SQL + '; SELECT 1'}, {'sql_text': SQL.replace(':source', ':unexpected')},
])
def test_invalid_or_disabled_formulas_fail_closed_before_execution(changes):
    connection = Connection(dict(sql_text=SQL, scope='shared_market', enabled=True) | changes)
    with pytest.raises(HTTPException) as exc:
        execute_formula(connection, 'market.signals', PARAMS)
    assert exc.value.status_code == 503
    assert len(connection.calls) == 3


def test_missing_result_contract_or_database_error_does_not_leak_sql():
    for connection in [Connection(columns={'symbol'}), Connection(columns=CONTRACTS['market.signals']['columns'] | {'unexpected_secret'}), Connection(fail=True)]:
        with pytest.raises(HTTPException) as exc:
            execute_formula(connection, 'market.signals', PARAMS)
        assert exc.value.status_code == 503
        assert 'private' not in exc.value.detail and 'SELECT' not in exc.value.detail


def test_direct_db_edit_is_read_on_each_execution_without_code_cache():
    changed = SQL.replace('r.score DESC NULLS LAST', 'r.score ASC NULLS FIRST')
    connection = Connection(dict(sql_text=changed, scope='shared_market', enabled=True))
    execute_formula(connection, 'market.signals', PARAMS)
    assert changed in connection.calls[3][0]


def test_unknown_names_and_unbounded_pages_are_rejected():
    for kwargs in [{'name': 'user.supplied.sql'}, {'limit': 9999}, {'offset': -1}]:
        values = dict(name='market.signals', params=PARAMS) | kwargs
        connection = Connection()
        with pytest.raises(ValueError): execute_formula(connection, **values)
        assert connection.calls == []


def test_aggregate_formula_rejects_missing_row_instead_of_breaking_consumer():
    name = 'market.universe'
    seed = importlib.import_module('migrations.versions.039_shared_formulas').FORMULAS[name]
    connection = Connection(dict(sql_text=seed, scope='shared_market', enabled=True), columns=CONTRACTS[name]['columns'])
    with pytest.raises(HTTPException) as exc:
        execute_formula(connection, name, {}, limit=1)
    assert exc.value.status_code == 503
