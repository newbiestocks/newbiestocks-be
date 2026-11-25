"""Siapkan file konfigurasi lokal tanpa menampilkan password."""
from getpass import getpass
from pathlib import Path
from secrets import token_urlsafe
from urllib.parse import quote
from dotenv import set_key

root = Path(__file__).resolve().parent.parent
target = root / '.env'
if target.exists():
    raise SystemExit('.env sudah ada dan tidak diubah.')
password = getpass('Password PostgreSQL newbiestock_dev: ')
if not password:
    raise SystemExit('Password kosong; file belum dibuat.')
target.write_text((root / '.env.example').read_text(encoding='utf-8-sig'), encoding='utf-8')
set_key(target, 'DEVELOPMENT_APP_SECRET_KEY', token_urlsafe(48))
set_key(target, 'DEVELOPMENT_DATABASE_URL', f'postgresql+psycopg://newbiestock_dev:{quote(password, safe="")}@localhost:5432/newbie_stocks')
print('.env dibuat. Konfigurasi test dan production belum diaktifkan.')
