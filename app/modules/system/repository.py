"""Ringkasan status data yang sudah tersimpan, tanpa menghubungi provider."""
from sqlalchemy import text
from app.db.connection import get_engine

def data_status():
    with get_engine().connect() as connection:
        # Akses indeks primary key, bukan menghitung seluruh baris historis.
        latest = {}
        for name, table in (('market', 'bei_eod_summary'), ('fundamental', 'stock_fundamental'), ('calendar', 'calendar_event')):
            row = connection.execute(text(f'SELECT fetched_at FROM {table} ORDER BY id DESC LIMIT 1')).mappings().first()
            latest[name] = row['fetched_at'] if row else None
        sync_rows = connection.execute(text("SELECT provider,status,last_attempt,last_success FROM provider_sync ORDER BY provider")).mappings().all()
        providers = [dict(row) for row in sync_rows]
        gdelt = next((item for item in providers if item["provider"] == "gdelt"), None)
        return {'latest_import':latest, 'gdelt':gdelt, 'providers':providers}
