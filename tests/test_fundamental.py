"""Uji fundamental dan batas ketersediaan point-in-time."""
import os
import secrets
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Memerlukan database test khusus')
def test_fundamental_import_versions_and_point_in_time(tmp_path):
    from app.core.security import hash_token
    from app.db.connection import get_engine
    from app.main import app
    from app.modules.auth import repository
    engine = get_engine(); suffix = secrets.token_hex(8)
    email, source = f'fund-{suffix}@example.invalid', f'fund-{suffix}'
    token = secrets.token_urlsafe(32); url = f'https://example.invalid/{suffix}'
    csv_file = tmp_path / 'fundamental.csv'
    header = 'symbol,fiscal_period,metric,value,unit,source,source_url,available_at\n'
    first = f'BBCA,2023-12-31,revenue,1000,IDR,{source},{url},2024-04-01T10:00:00+07:00\n'
    revised = f'BBCA,2023-12-31,revenue,1200,IDR,{source},{url},2025-04-01T10:00:00+07:00\n'
    command = [sys.executable,'-m','scripts.importers.import_fundamentals',str(csv_file)]
    env = {**os.environ,'APP_ENV':'test'}; cwd = Path(__file__).resolve().parents[1]
    try:
        csv_file.write_text(header+first+'BBCA,2023-12-31,unknown,1,IDR,x,https://example.invalid,2024-01-01T00:00:00Z\n',encoding='utf-8')
        assert subprocess.run(command,cwd=cwd,env=env,capture_output=True).returncode != 0
        with engine.connect() as conn: assert conn.execute(text('SELECT count(*) FROM stock_fundamental WHERE source=:source'), {'source':source}).scalar_one() == 0
        csv_file.write_text(header+first+revised,encoding='utf-8')
        assert '2 observasi baru; 0 sudah tercatat' in subprocess.run(command,cwd=cwd,env=env,capture_output=True,text=True,check=True).stdout
        assert '0 observasi baru; 2 sudah tercatat' in subprocess.run(command,cwd=cwd,env=env,capture_output=True,text=True,check=True).stdout
        repository.create_user(email,'test-only'); user=repository.find_user(email)
        repository.create_session(hash_token(token),user['id'],datetime.now(timezone.utc)+timedelta(hours=1))
        with TestClient(app) as client:
            path = '/api/v1/stocks/BBCA/fundamentals'
            assert client.get(path).status_code == 401
            client.cookies.set('newbiestock_session',token)
            # Impor yang baru dilakukan tidak boleh muncul pada waktu acuan di masa lalu.
            assert client.get(path,params={'source':source,'as_of':'2024-12-01T00:00:00Z'}).json()['data'] == []
            latest = client.get(path,params={'source':source}).json()['data']
            assert len(latest) == 1 and latest[0]['value'] == '1200.000000'
            # Data uji sintetis memodelkan dua versi yang memang sudah tercatat pada masanya.
            with engine.begin() as conn:
                conn.execute(text("UPDATE stock_fundamental SET fetched_at=CASE WHEN available_at < '2025-01-01T00:00:00Z' THEN '2024-05-01T00:00:00Z'::timestamptz ELSE '2025-05-01T00:00:00Z'::timestamptz END WHERE source=:source"), {'source':source})
            historical = client.get(path,params={'source':source,'as_of':'2024-12-01T00:00:00Z'}).json()['data']
            assert len(historical) == 1 and historical[0]['value'] == '1000.000000'
            assert client.get(path,params={'as_of':'2024-12-01T00:00:00'}).status_code == 422
            with engine.begin() as conn: conn.execute(text('DELETE FROM cfg_user_role WHERE user_id=:id'), {'id':user['id']})
            assert client.get(path).status_code == 403
    finally:
        with engine.begin() as conn:
            conn.execute(text('DELETE FROM stock_fundamental WHERE source=:source'), {'source':source})
            conn.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email':email})
