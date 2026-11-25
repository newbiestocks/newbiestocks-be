"""Impor kalender lokal dari sumber yang pengguna berhak gunakan."""
import argparse
import csv
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from sqlalchemy import text
from app.db.connection import get_engine

parser = argparse.ArgumentParser(description='Impor kalender peristiwa dari CSV.')
parser.add_argument('file', type=Path, help='CSV: title,region,scheduled_at,importance,source,source_url')
args = parser.parse_args()
rows = []
with args.file.open(encoding='utf-8-sig', newline='') as file:
    for number, row in enumerate(csv.DictReader(file), start=2):
        try:
            title = row['title'].strip(); region = row['region'].strip()
            source = row['source'].strip(); url = row['source_url'].strip()
            importance = row['importance'].strip().lower()
            scheduled = datetime.fromisoformat(row['scheduled_at'].strip().replace('Z', '+00:00'))
            parsed = urlsplit(url)
            if not title or len(title) > 200 or not region or len(region) > 80 or not source or len(source) > 100:
                raise ValueError('judul, wilayah, atau sumber tidak valid')
            if importance not in ('low', 'medium', 'high') or scheduled.utcoffset() is None:
                raise ValueError('importance atau zona waktu tidak valid')
            if not 1900 <= scheduled.year <= 9998:
                raise ValueError('tahun di luar rentang')
            if any(char.isspace() or ord(char) < 32 for char in url) or parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username is not None or parsed.password is not None or len(url) > 2048:
                raise ValueError('URL sumber tidak valid')
            rows.append({'title':title,'region':region,'scheduled_at':scheduled,'importance':importance,'source':source,'source_url':url})
            if len(rows) > 10000: raise ValueError('maksimal 10000 baris per impor')
        except (KeyError, ValueError, TypeError) as exc:
            raise SystemExit(f'Baris {number} tidak valid: {exc}') from None
if not rows: raise SystemExit('CSV kosong atau tidak memiliki baris data')
with get_engine().begin() as connection:
    inserted = 0
    for row in rows:
        result = connection.execute(text("INSERT INTO calendar_event(title,region,scheduled_at,importance,source,source_url) VALUES (:title,:region,:scheduled_at,:importance,:source,:source_url) ON CONFLICT (source_url,scheduled_at,title) DO NOTHING"), row)
        inserted += result.rowcount
print(f'{inserted} peristiwa ditambahkan; {len(rows) - inserted} duplikat dilewati.')
