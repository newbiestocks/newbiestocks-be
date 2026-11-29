"""Back up and remove retired stock providers; never touches personal ledgers."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from sqlalchemy import text
from app.db.connection import get_engine

FILTERS = {
    'market_close': "source='api.co.id' OR (source='yahoo.finance' AND symbol<>'^JKSE')",
    'market_indicator': "source IN ('api.co.id','yahoo.finance')",
    'provider_sync': "provider='api.co.id'",
    'market_sync_checkpoint': "provider='api.co.id' OR (provider='yahoo.finance' AND symbol<>'^JKSE')",
    'provider_api_usage': "provider='api.co.id'",
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    with get_engine().begin() as connection:
        connection.execute(text("SET LOCAL lock_timeout = '5s'"))
        connection.execute(text("SELECT pg_advisory_xact_lock(hashtextextended('retire-stock-providers',0))"))
        connection.execute(text('LOCK TABLE market_close,market_indicator IN SHARE ROW EXCLUSIVE MODE'))
        backup = {'created_at': datetime.now(timezone.utc).isoformat(), 'tables': {}}
        for table, where in FILTERS.items():
            backup['tables'][table] = [dict(row) for row in connection.execute(text(f'SELECT * FROM {table} WHERE {where}')).mappings()]
        print('Affected rows:', {table: len(rows) for table, rows in backup['tables'].items()})
        if not args.apply:
            return
        before_bei = connection.execute(text('SELECT count(*) FROM bei_eod_summary')).scalar_one()
        before_ihsg = connection.execute(text("SELECT count(*) FROM market_close WHERE source='yahoo.finance' AND symbol='^JKSE'")).scalar_one()
        path = Path('backups') / ('retired_sources_' + datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S') + '.json')
        path.parent.mkdir(exist_ok=True)
        with path.open('x', encoding='utf-8') as handle:
            json.dump(backup, handle, default=str, ensure_ascii=False, indent=2)
        restored = json.loads(path.read_text(encoding='utf-8'))
        if any(len(restored['tables'][key]) != len(rows) for key, rows in backup['tables'].items()):
            raise RuntimeError('Backup verification failed')
        for table in ('market_indicator', 'market_sync_checkpoint', 'provider_api_usage', 'provider_sync', 'market_close'):
            connection.execute(text(f'DELETE FROM {table} WHERE {FILTERS[table]}'))
        if connection.execute(text('SELECT count(*) FROM bei_eod_summary')).scalar_one() != before_bei:
            raise RuntimeError('BEI row count changed')
        if connection.execute(text("SELECT count(*) FROM market_close WHERE source='yahoo.finance' AND symbol='^JKSE'")).scalar_one() != before_ihsg:
            raise RuntimeError('IHSG row count changed')
        print('Backup:', path)
        print('Preserved:', {'BEI': before_bei, 'IHSG': before_ihsg})
    print('Cleanup committed')

if __name__ == '__main__':
    main()
