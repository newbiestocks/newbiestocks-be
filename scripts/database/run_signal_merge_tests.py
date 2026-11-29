"""Run opt-in integration tests on a new, disposable schema-only database."""
import argparse
import importlib
import os
from pathlib import Path
import subprocess
import sys
import uuid

from sqlalchemy import create_engine, text
from app.db.connection import get_engine


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--suite', choices=['signal','calendar'], default='signal')
    parser.add_argument('--schema-backup', type=Path, required=True, help='Baseline backup (signal:040, calendar:042); only schema is restored')
    args = parser.parse_args()
    if not args.schema_backup.is_file():
        raise RuntimeError('Schema backup not found')
    source_url = get_engine().url
    name = 'codex_' + args.suite + '_' + uuid.uuid4().hex[:12] + '_test'
    assert name.endswith('_test') and name != source_url.database
    admin = create_engine(source_url.set(database='postgres'), isolation_level='AUTOCOMMIT')
    target_url = source_url.set(database=name)
    env = os.environ.copy()
    env.update(PGHOST=target_url.host or 'localhost', PGPORT=str(target_url.port or 5432),
               PGUSER=target_url.username or '', PGPASSWORD=target_url.password or '', PGDATABASE=name,
               APP_ENV='test', TEST_DATABASE_URL=target_url.render_as_string(hide_password=False),
               SIGNAL_INTEGRATION_DATABASE_URL=target_url.render_as_string(hide_password=False),
               TEST_APP_SECRET_KEY='disposable-test-secret-key-at-least-32-characters',
               TEST_CORS_ORIGINS='http://localhost:5173')
    env['CALENDAR_INTEGRATION_DATABASE_URL'] = target_url.render_as_string(hide_password=False)
    target = None
    created = False
    try:
        with admin.connect() as c:
            c.execute(text('CREATE DATABASE "' + name + '"'))
        created = True
        restore = subprocess.run(['C:/Program Files/PostgreSQL/15/bin/pg_restore.exe',
            '--schema-only','--no-owner','--no-privileges','--exit-on-error','--dbname',name,
            str(args.schema_backup)], env=env, capture_output=True)
        if restore.returncode:
            raise RuntimeError('Schema-only restore failed')
        target = create_engine(target_url)
        seed038 = importlib.import_module('migrations.versions.038_formula')
        seed039 = importlib.import_module('migrations.versions.039_shared_formulas')
        with target.begin() as c:
            c.execute(text('INSERT INTO alembic_version VALUES (:revision)'), {'revision':'040_remove_unused_xbrl' if args.suite=='signal' else '042_news_relevance'})
            formulas = {'market.signals':seed038.SIGNALS_SQL, **seed039.FORMULAS}
            if args.suite=='calendar':
                formulas.update(importlib.import_module('migrations.versions.041_unified_market_signal').NEW_SQL)
                formulas.update(importlib.import_module('migrations.versions.042_news_relevance').FORMULAS)
            for key, sql in formulas.items():
                c.execute(text('INSERT INTO formula(name,sql_text) VALUES(:name,:sql)'), {'name':key,'sql':sql})
            if args.suite=='signal':
                c.execute(text("INSERT INTO market_signal(symbol,signal_date,source,signal,data_status) VALUES ('TEST','2026-11-27','bei.public.eod','HOLD','validated'),('TEST','2026-11-29','bei.public.eod','BUY','validated')"))
                c.execute(text("INSERT INTO market_signal_current(symbol,signal_date,source,signal,data_status) VALUES ('TEST','2026-11-29','bei.public.eod','BUY','validated')"))
        test_file='tests/test_signal_merge_integration.py' if args.suite=='signal' else 'tests/test_calendar_integration.py'
        result = subprocess.run([sys.executable,'-m','pytest','-q',test_file], env=env)
        return result.returncode
    finally:
        if target is not None:
            target.dispose()
        if created:
            with admin.connect() as c:
                c.execute(text('DROP DATABASE "' + name + '" WITH (FORCE)'))
            print('Disposable test database removed.')
        admin.dispose()


if __name__ == '__main__':
    raise SystemExit(main())
