"""Impor metrik fundamental dari CSV yang memiliki hak penggunaan."""
import argparse
import csv
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
from urllib.parse import urlsplit
from sqlalchemy import text
from app.db.connection import get_engine

METRICS = {'revenue','net_income','assets','liabilities','equity','eps','per','pbv','roe','der','revenue_growth','earnings_growth','dividend'}
parser = argparse.ArgumentParser(description='Impor metrik fundamental tanpa menimpa versi lama.')
parser.add_argument('file', type=Path, help='CSV: symbol,fiscal_period,metric,value,unit,source,source_url,available_at')
args = parser.parse_args()
rows = []
with args.file.open(encoding='utf-8-sig', newline='') as file:
    for number, row in enumerate(csv.DictReader(file), start=2):
        try:
            symbol = row['symbol'].strip().upper(); metric = row['metric'].strip().lower()
            period = date.fromisoformat(row['fiscal_period'].strip())
            value = Decimal(row['value'].strip()); unit = row['unit'].strip(); source = row['source'].strip()
            url = row['source_url'].strip(); parsed = urlsplit(url)
            available = datetime.fromisoformat(row['available_at'].strip().replace('Z','+00:00'))
            if not re.fullmatch(r'[A-Z0-9.^-]{1,16}', symbol) or metric not in METRICS:
                raise ValueError('simbol atau metrik tidak valid')
            if not value.is_finite() or value.copy_abs() >= Decimal('1000000000000000000') or value.as_tuple().exponent < -6:
                raise ValueError('nilai maksimal 18 digit sebelum koma dan 6 desimal')
            if not unit or len(unit) > 40 or not source or len(source) > 100 or available.utcoffset() is None:
                raise ValueError('unit, sumber, atau zona waktu tidak valid')
            if any(char.isspace() or ord(char) < 32 for char in url) or parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username is not None or parsed.password is not None or len(url) > 2048:
                raise ValueError('URL sumber tidak valid')
            rows.append({'symbol':symbol,'fiscal_period':period,'metric':metric,'value':value,'unit':unit,'source':source,'source_url':url,'available_at':available})
            if len(rows) > 10000: raise ValueError('maksimal 10000 baris per impor')
        except (KeyError, ValueError, InvalidOperation, TypeError) as exc:
            raise SystemExit(f'Baris {number} tidak valid: {exc}') from None
if not rows: raise SystemExit('CSV kosong atau tidak memiliki baris data')
with get_engine().begin() as connection:
    inserted = 0
    for row in rows:
        result = connection.execute(text("INSERT INTO stock_fundamental(symbol,fiscal_period,metric,value,unit,source,source_url,available_at) VALUES (:symbol,:fiscal_period,:metric,:value,:unit,:source,:source_url,:available_at) ON CONFLICT (symbol,fiscal_period,metric,source,available_at) DO NOTHING"), row)
        inserted += result.rowcount
print(f'{inserted} observasi ditambahkan; {len(rows) - inserted} duplikat dilewati.')
