"""Signal consolidation guards; no application database access."""
import importlib

import pytest

from app.db.formula import validate_sql

migration = importlib.import_module('migrations.versions.041_unified_market_signal')


@pytest.mark.parametrize('name', migration.NEW_SQL)
def test_merged_formula_keeps_parameter_contract_and_single_storage(name):
    sql = migration.NEW_SQL[name]
    validate_sql(sql, name)
    assert 'market_signal_current' not in sql
    assert 'FROM market_signal stored' in sql
    if name == 'market.signals':
        assert '(is_current OR NOT :latest)' in sql
        assert '(:latest OR signal_date=:signal_date)' in sql


class Connection:
    def __init__(self, *, locked=True, customized=False, extra=False):
        self.locked, self.customized, self.extra = locked, customized, extra
        self.calls = []

    def execute(self, sql, params=None):
        statement = str(sql)
        self.calls.append(statement)
        if 'pg_try_advisory' in statement:
            self.value = self.locked
        elif 'SELECT sql_text' in statement:
            self.value = 'SELECT 1' if self.customized else migration.OLD_SQL[params['name']]
        return self

    def scalar_one(self):
        return self.value

    def scalars(self):
        return self

    def all(self):
        return ['custom.signal'] if self.extra else []


@pytest.mark.parametrize('options,message', [
    ({'locked': False}, 'Publication is running'),
    ({'customized': True}, 'Customized signal formula'),
    ({'extra': True}, 'Additional signal formula'),
])
def test_migration_refuses_concurrent_publication_and_unreviewed_sql(options, message):
    connection = Connection(**options)
    with pytest.raises(RuntimeError, match=message):
        migration.guard(connection, migration.OLD_SQL)
    assert not any('DROP' in sql or 'UPDATE' in sql for sql in connection.calls)


def test_formula_rewrite_uses_normal_audited_updates():
    connection = Connection()
    migration.update_formulas(connection, migration.NEW_SQL)
    assert len(connection.calls) == 2
    assert all(sql.startswith('UPDATE formula SET sql_text=') for sql in connection.calls)
