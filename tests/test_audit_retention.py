"""Retention boundaries and worker locking without a database connection."""
from contextlib import contextmanager
from types import SimpleNamespace

from app.core import audit_retention as retention


def engine(monkeypatch, batches=(), locked=True):
    statements = []
    remaining = iter(batches)

    def execute(query, params=None):
        sql = str(query)
        statements.append((sql, params))
        if 'pg_try_advisory_xact_lock' in sql:
            return SimpleNamespace(scalar_one=lambda: locked)
        if 'DELETE FROM role_audit' in sql:
            return SimpleNamespace(rowcount=next(remaining))
        return SimpleNamespace(rowcount=1)

    @contextmanager
    def begin():
        yield SimpleNamespace(execute=execute)

    monkeypatch.setattr(retention, 'get_engine', lambda: SimpleNamespace(begin=begin))
    return statements


def test_cleanup_uses_90_day_strict_cutoff_and_records_summary(monkeypatch):
    statements = engine(monkeypatch, [1000, 3])
    assert retention.cleanup_expired_audit() == 1003
    deletions = [(sql, params) for sql, params in statements if 'DELETE FROM' in sql]
    assert len(deletions) == 2
    assert all('created_at < CURRENT_TIMESTAMP' in sql and 'SKIP LOCKED' in sql for sql, _ in deletions)
    assert all(params == {'days': 90, 'batch': 1000} for _, params in deletions)
    assert statements[-1][1] == {'days': 90, 'deleted': 1003}
    assert 'audit_retention' in statements[-1][0]


def test_cleanup_does_not_duplicate_work_or_empty_summaries(monkeypatch):
    statements = engine(monkeypatch, locked=False)
    assert retention.cleanup_expired_audit() == 0
    assert not any('DELETE FROM' in sql for sql, _ in statements)
    statements = engine(monkeypatch, [0])
    assert retention.cleanup_expired_audit() == 0
    assert not any('INSERT INTO' in sql for sql, _ in statements)


def test_cleanup_limits_each_transaction_to_10000_rows(monkeypatch):
    statements = engine(monkeypatch, [1000] * 10)
    assert retention.cleanup_expired_audit() == 10000
    assert sum('DELETE FROM' in sql for sql, _ in statements) == 10
