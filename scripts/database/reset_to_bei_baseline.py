"""Explicit, backed-up data reset preserving BEI, IHSG and account infrastructure."""
import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import text

from app.db.connection import get_engine

KEEP_TABLES = {
    'alembic_version', 'auth_attempt', 'bei_eod_summary', 'idx_issuer_universe',
    'issuer_classification', 'mst_user', 'mst_role', 'mst_permission',
    'cfg_user_role', 'cfg_role_permission', 'trx_user_session', 'user_setting',
    'user_setting_audit', 'notification_setting', 'notification_setting_audit',
    'formula', 'role_audit',
}
# Child rows are removed before parent accounts. No CASCADE or identity reset.
EMPTY_TABLES = [
    'position_trailing_history', 'position_trailing_state',
    'paper_order', 'paper_position', 'paper_account',
    'portfolio_audit', 'portfolio_position', 'portfolio_transaction',
    'portfolio_cash_entry', 'portfolio', 'backtest_run', 'model_registry',
    'market_signal', 'market_indicator', 'stock_fundamental',
    'news_article', 'calendar_event', 'notification', 'trx_user_favorite',
    'user_source_preference', 'provider_api_usage',
]
FILTERED = {
    'market_close': "NOT (source='yahoo.finance' AND symbol='^JKSE')",
    'market_sync_checkpoint': "NOT (provider='yahoo.finance' AND symbol='^JKSE')",
    'provider_sync': "provider <> 'yahoo.finance'",
}


def fingerprint(connection, table, where='TRUE'):
    # Only fixed internal table/predicate names are used, never request input.
    return dict(connection.execute(text(f'''
        SELECT count(*) AS rows, md5(coalesce(string_agg(h,'' ORDER BY h),'')) AS hash
        FROM (SELECT md5(to_jsonb(t)::text) AS h FROM "{table}" t WHERE {where}) s
    ''')).mappings().one())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--backup', type=Path)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    if args.apply:
        if not args.backup or not args.backup.is_file() or args.backup.stat().st_size == 0:
            raise RuntimeError('A verified full backup is required')
        result = subprocess.run(['C:/Program Files/PostgreSQL/15/bin/pg_restore.exe',
                                 '--list', str(args.backup)], capture_output=True)
        if result.returncode:
            raise RuntimeError('Backup catalog verification failed')
    engine = get_engine()
    report = {'at': datetime.now(timezone.utc).isoformat(), 'applied': args.apply,
              'backup': str(args.backup) if args.backup else None}
    with engine.begin() as connection:
        connection.execute(text("SET LOCAL lock_timeout='5s'"))
        connection.execute(text("SET LOCAL statement_timeout='30s'"))
        connection.execute(text("SELECT pg_advisory_xact_lock(hashtextextended('bei-baseline-reset',0))"))
        tables = set(connection.execute(text("SELECT tablename FROM pg_tables WHERE schemaname='public'")).scalars())
        expected = KEEP_TABLES | set(EMPTY_TABLES) | set(FILTERED)
        if tables != expected:
            raise RuntimeError('Table inventory changed; review reset scope before continuing')
        if args.apply:
            names = ','.join('"' + name + '"' for name in sorted(tables))
            connection.execute(text('LOCK TABLE ' + names + ' IN SHARE ROW EXCLUSIVE MODE'))
        preserved = {table: fingerprint(connection, table) for table in sorted(KEEP_TABLES)}
        for table, where in FILTERED.items():
            preserved[table] = fingerprint(connection, table, 'NOT (' + where + ')')
        affected = {table: connection.execute(text(f'SELECT count(*) FROM "{table}"')).scalar_one() for table in EMPTY_TABLES}
        affected.update({table: connection.execute(text(f'SELECT count(*) FROM "{table}" WHERE {where}')).scalar_one() for table, where in FILTERED.items()})
        report.update(preserved=preserved, affected=affected)
        print('Planned removals:', json.dumps(affected))
        if args.apply:
            for table in EMPTY_TABLES:
                connection.execute(text(f'DELETE FROM "{table}"'))
            for table, where in FILTERED.items():
                connection.execute(text(f'DELETE FROM "{table}" WHERE {where}'))
            for table in sorted(KEEP_TABLES):
                if fingerprint(connection, table) != preserved[table]:
                    raise RuntimeError('Protected table changed: ' + table)
            for table, where in FILTERED.items():
                if fingerprint(connection, table, 'NOT (' + where + ')') != preserved[table]:
                    raise RuntimeError('Protected source rows changed: ' + table)
            for table in EMPTY_TABLES:
                if connection.execute(text(f'SELECT count(*) FROM "{table}"')).scalar_one():
                    raise RuntimeError('Table is not empty: ' + table)
            for table, where in FILTERED.items():
                if connection.execute(text(f'SELECT count(*) FROM "{table}" WHERE {where}')).scalar_one():
                    raise RuntimeError('Excluded sources remain: ' + table)
            connection.execute(text('''
                INSERT INTO role_audit(actor_id,target_id,action,details)
                VALUES (NULL,NULL,'database_cleanup',CAST(:details AS jsonb))
            '''), {'details': json.dumps({'category': 'delete', 'outcome': 'success',
                'scope': 'bei_ihsg_account_baseline', 'removed': affected,
                'backup': str(args.backup), 'authorization': 'explicit_user_reset_request'})})
            report['protected_fingerprints_match'] = True
        # A failed report write rolls the data transaction back as well.
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2, default=str) + '\n', encoding='utf-8')
    print('Reset applied' if args.apply else 'Dry run only', '; report:', args.report)


if __name__ == '__main__':
    main()
