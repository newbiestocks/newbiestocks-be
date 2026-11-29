"""Migration guards and reversible DDL; no DB connection."""
import importlib.util
from io import StringIO
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations


def load_draft():
    path = Path(__file__).resolve().parents[1] / 'migrations/versions/040_remove_unused_xbrl.py'
    spec = importlib.util.spec_from_file_location('unused_xbrl_draft', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize('rows', [0, 1])
def test_cleanup_locks_and_refuses_nonempty_tables(monkeypatch, rows):
    module = load_draft()
    calls = []
    class Connection:
        def execute(self, query):
            calls.append(str(query))
            return self
        def scalar_one(self): return rows
    class Op:
        def get_bind(self): return Connection()
        def drop_table(self, name): calls.append('DROP TABLE ' + name)
    monkeypatch.setattr(module, 'op', Op())
    if rows:
        with pytest.raises(RuntimeError, match='berisi data'): module.upgrade()
        assert not any(query.startswith('DROP') for query in calls)
    else:
        module.upgrade()
        assert calls[-2:] == ['DROP TABLE xbrl_fact', 'DROP TABLE xbrl_document']
    assert 'ACCESS EXCLUSIVE' in calls[1]
    assert not any('CASCADE' in query for query in calls)


def test_downgrade_recreates_original_tables_indexes_and_constraints(monkeypatch):
    module = load_draft()
    output = StringIO()
    context = MigrationContext.configure(dialect_name='postgresql', opts={'as_sql': True, 'output_buffer': output})
    monkeypatch.setattr(module, 'op', Operations(context))
    module.downgrade()
    sql = output.getvalue()
    assert sql.index('CREATE TABLE xbrl_document') < sql.index('CREATE TABLE xbrl_fact')
    assert 'REFERENCES xbrl_document (id) ON DELETE CASCADE' in sql
    assert 'CREATE INDEX ix_xbrl_fact_dimensions' in sql
    assert 'uq_xbrl_document_sha256' in sql
    assert 'uq_xbrl_fact_document_index' in sql
