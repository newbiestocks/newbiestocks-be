"""Opt-in integration check, only on a disposable codex_signal_*_test database."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError
from app.db.formula import execute_formula


def test_signal_merge_roundtrip_upsert_concurrency_and_audit():
    value = os.environ.get('SIGNAL_INTEGRATION_DATABASE_URL')
    if not value:
        pytest.skip('Disposable integration database not provided')
    url = make_url(value)
    assert url.database.startswith('codex_signal_') and url.database.endswith('_test')
    engine = create_engine(url)

    def migrate(target):
        subprocess.run([sys.executable, '-m', 'alembic', 'upgrade' if target.startswith('041') else 'downgrade', target], check=True, capture_output=True)

    def rows():
        with engine.connect() as c:
            return sorted((r.symbol, str(r.signal_date), r.signal, r.is_current) for r in c.execute(text('SELECT symbol,signal_date,signal,is_current FROM market_signal')))

    try:
        migrate('041_unified_market_signal')
        before = rows()
        assert len(before) == 3
        with engine.connect() as c:
            assert c.execute(text("SELECT count(*) FROM market_signal WHERE is_current")).scalar_one() == 1
            assert c.execute(text("SELECT version FROM formula WHERE name='market.signals'")).scalar_one() == 2
            assert c.execute(text("SELECT jsonb_array_length(history) FROM formula WHERE name='market.signals'")).scalar_one() == 1
            assert c.execute(text("SELECT to_regclass('market_signal_current')")).scalar_one() is None

        filters = dict(signal_date=date(2026,11,29), source='bei.public.eod', latest=True, signal=None, symbol=None)
        with engine.connect() as c:
            current = execute_formula(c, 'market.signals', filters)
            assert len(current) == 1 and current[0]['signal'] == 'BUY'
        with engine.connect() as c:
            archived = execute_formula(c, 'market.signals', {**filters, 'latest':False, 'signal_date':date(2026,11,27)})
            assert len(archived) == 1 and archived[0]['signal'] == 'HOLD'
        with engine.connect() as c:
            assert execute_formula(c, 'market.signals', filters, count=True) == 1
        with engine.connect() as c:
            coverage = execute_formula(c, 'market.coverage.totals', {'signal_date':date(2026,11,29), 'source':'bei.public.eod'}, limit=1)
            assert len(coverage) == 1 and coverage[0]['universe_total'] == 0

        migrate('040_remove_unused_xbrl')
        with engine.connect() as c:
            assert c.execute(text('SELECT count(*) FROM market_signal')).scalar_one() == 2
            assert c.execute(text('SELECT count(*) FROM market_signal_current')).scalar_one() == 1
        migrate('041_unified_market_signal')
        assert rows() == before

        statement = text("""INSERT INTO market_signal(symbol,signal_date,source,signal,data_status,is_current)
            VALUES('TEST',:day,'bei.public.eod','BUY','validated',TRUE)
            ON CONFLICT(symbol,source) WHERE is_current
            DO UPDATE SET signal_date=EXCLUDED.signal_date,signal=EXCLUDED.signal""")
        barrier = Barrier(2)
        def publish():
            with engine.begin() as c:
                c.execute(text("SET LOCAL statement_timeout='5000ms'"))
                barrier.wait(timeout=5)
                c.execute(statement, {'day': date(2026,11,30)})
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(publish) for _ in range(2)]
            for future in futures:
                future.result(timeout=10)
        with engine.connect() as c:
            assert c.execute(text('SELECT count(*) FROM market_signal')).scalar_one() == 3
            assert c.execute(text('SELECT count(*) FROM market_signal WHERE NOT is_current')).scalar_one() == 2
            assert c.execute(text('SELECT max(signal_date) FROM market_signal WHERE is_current')).scalar_one() == date(2026,11,30)

        with engine.begin() as c:
            c.execute(text("INSERT INTO market_signal(symbol,signal_date,source,signal,data_status) VALUES('TEST','2026-11-27','bei.public.eod','SELL','validated') ON CONFLICT(symbol,signal_date,source) WHERE NOT is_current DO UPDATE SET signal=EXCLUDED.signal"))
        with engine.connect() as c:
            assert c.execute(text('SELECT count(*) FROM market_signal')).scalar_one() == 3
            assert c.execute(text("SELECT signal FROM market_signal WHERE symbol='TEST' AND signal_date='2026-11-27' AND NOT is_current")).scalar_one() == 'SELL'

        with engine.connect() as c:
            c.execute(text('SET TRANSACTION READ ONLY'))
            with pytest.raises(DBAPIError):
                c.execute(statement, {'day':date(2026,12,1)})
            c.rollback()

        # The session advisory lock also blocks the migration's transaction lock.
        with engine.connect().execution_options(isolation_level='AUTOCOMMIT') as c:
            c.execute(text('SELECT pg_advisory_lock(739284611)'))
            try:
                with pytest.raises(subprocess.CalledProcessError):
                    migrate('040_remove_unused_xbrl')
            finally:
                c.execute(text('SELECT pg_advisory_unlock(739284611)'))
        with engine.connect() as c:
            assert c.execute(text('SELECT version_num FROM alembic_version')).scalar_one() == '041_unified_market_signal'

        # A manual edit is audited, and downgrade must refuse to overwrite it.
        with engine.begin() as c:
            c.execute(text("UPDATE formula SET sql_text=sql_text || ' ' WHERE name='market.signals'"))
        with pytest.raises(subprocess.CalledProcessError):
            migrate('040_remove_unused_xbrl')
        with engine.connect() as c:
            assert c.execute(text('SELECT count(*) FROM market_signal')).scalar_one() == 3
            assert c.execute(text('SELECT version_num FROM alembic_version')).scalar_one() == '041_unified_market_signal'
    finally:
        engine.dispose()
