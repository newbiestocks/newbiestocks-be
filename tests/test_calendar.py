"""Uji impor kalender, zona waktu, dan permission."""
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
def test_calendar_import_is_atomic_and_scoped(tmp_path):
    from app.core.security import hash_token
    from app.db.connection import get_engine
    from app.main import app
    from app.modules.auth import repository
    suffix = secrets.token_hex(8)
    email = f'calendar-{suffix}@example.invalid'; url = f'https://example.invalid/{suffix}'
    token = secrets.token_urlsafe(32); engine = get_engine()
    csv_file = tmp_path / 'calendar.csv'
    header = 'title,region,scheduled_at,importance,source,source_url\n'
    valid = f'Rapat contoh,Indonesia,2025-01-02T10:00:00+07:00,high,Sumber contoh,{url}\n'
    command = [sys.executable,'-m','scripts.importers.import_calendar',str(csv_file)]
    env = {**os.environ,'APP_ENV':'test'}
    cwd = Path(__file__).resolve().parents[1]
    try:
        csv_file.write_text(header + valid + 'Rusak,ID,2025-01-02T10:00:00,high,Sumber,javascript:bad\n', encoding='utf-8')
        assert subprocess.run(command,cwd=cwd,env=env,capture_output=True).returncode != 0
        with engine.connect() as conn:
            assert conn.execute(text('SELECT count(*) FROM calendar_event WHERE source_url=:url'), {'url':url}).scalar_one() == 0
        csv_file.write_text(header + valid, encoding='utf-8')
        dry_run = subprocess.run(command + ['--dry-run'],cwd=cwd,env=env,capture_output=True,text=True,check=True)
        assert 'DRY RUN' in dry_run.stdout
        with engine.connect() as conn:
            assert conn.execute(text('SELECT count(*) FROM calendar_event WHERE source_url=:url'), {'url':url}).scalar_one() == 0
        assert '1 peristiwa ditambahkan' in subprocess.run(command,cwd=cwd,env=env,capture_output=True,text=True,check=True).stdout
        assert '1 duplikat dilewati' in subprocess.run(command,cwd=cwd,env=env,capture_output=True,text=True,check=True).stdout
        repository.create_user(email, 'test-only')
        user = repository.find_user(email)
        repository.create_session(hash_token(token),user['id'],datetime.now(timezone.utc) + timedelta(hours=1))
        params = {'start':'2025-01-02T00:00:00+07:00','end':'2025-01-03T00:00:00+07:00','limit':100}
        with TestClient(app) as client:
            assert client.get('/api/v1/calendar',params=params).status_code == 401
            client.cookies.set('newbiestock_session',token)
            result = client.get('/api/v1/calendar',params=params)
            assert result.status_code == 200 and any(row['source_url'] == url for row in result.json()['data'])
            assert client.get('/api/v1/calendar',params={'start':'2025-01-02T00:00:00'}).status_code == 422
            assert client.get('/api/v1/calendar',params={'start':'2025-01-03T00:00:00+07:00','end':'2025-01-02T00:00:00+07:00'}).status_code == 422
            with engine.begin() as conn: conn.execute(text('DELETE FROM cfg_user_role WHERE user_id=:id'), {'id':user['id']})
            assert client.get('/api/v1/calendar',params=params).status_code == 403
    finally:
        with engine.begin() as conn:
            conn.execute(text('DELETE FROM calendar_event WHERE source_url=:url'), {'url':url})
            conn.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email':email})
