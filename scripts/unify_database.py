"""Ganti nama database aktif tanpa menghapus data atau membuat database test."""
import os
import re
import sys
import tempfile
from getpass import getpass
from pathlib import Path
from dotenv import dotenv_values
import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / '.env'
OLD_NAME = 'newbiestock_dev'
NEW_NAME = 'newbie_stocks'

class SetupError(Exception):
    """Pesan yang aman ditampilkan tanpa kredensial."""

def quote_env(value):
    return "'" + value.replace('\\', '\\\\').replace("'", "\\'") + "'"

def updated_env(original, changes):
    content = original.decode('utf-8-sig')
    for key, value in changes.items():
        pattern = re.compile(rf'^(?:export\s+)?{re.escape(key)}\s*=.*$', re.MULTILINE)
        content, count = pattern.subn(lambda _: f'{key}={quote_env(value)}', content)
        if count != 1: raise SetupError(f'Konfigurasi {key} tidak ditemukan tepat satu kali.')
    return content.encode('utf-8')

def replace_atomically(original, content):
    if ENV_FILE.read_bytes() != original:
        raise SetupError('.env berubah selama proses; konfigurasi tidak ditimpa.')
    descriptor, name = tempfile.mkstemp(prefix='.env-migration-', dir=ROOT)
    try:
        with os.fdopen(descriptor, 'wb') as stream:
            stream.write(content); stream.flush(); os.fsync(stream.fileno())
        os.replace(name, ENV_FILE)
    finally:
        if os.path.exists(name): os.unlink(name)

def main():
    try:
        original = ENV_FILE.read_bytes()
        values = dotenv_values(ENV_FILE, encoding='utf-8')
        dev = make_url(values['DEVELOPMENT_DATABASE_URL'])
        if dev.database != OLD_NAME or not dev.username:
            raise SetupError('URL development tidak menunjuk database lama yang diharapkan.')
        new_dev = dev.set(database=NEW_NAME).render_as_string(hide_password=False)
        updated = updated_env(original, {'DEVELOPMENT_DATABASE_URL':new_dev, 'TEST_DATABASE_URL':''})
    except (KeyError, TypeError, ValueError, OSError, SetupError):
        raise SystemExit('Konfigurasi awal tidak sesuai; tidak ada perubahan dilakukan.') from None

    admin_user = input('Akun administrator PostgreSQL [postgres]: ').strip() or 'postgres'
    admin_password = getpass('Sandi administrator PostgreSQL: ')
    params = {'host':dev.host or 'localhost','port':dev.port or 5432,'user':admin_user,'password':admin_password,'connect_timeout':5}
    renamed = False
    try:
        with psycopg.connect(dbname='postgres', autocommit=True, **params) as admin:
            role = admin.execute('SELECT rolsuper FROM pg_roles WHERE rolname=current_user').fetchone()
            if not role or not role[0]: raise SetupError('Akun administrator harus Superuser PostgreSQL.')
            names = {row[0] for row in admin.execute('SELECT datname FROM pg_database WHERE datname IN (%s,%s)', (OLD_NAME,NEW_NAME)).fetchall()}
            if OLD_NAME not in names or NEW_NAME in names: raise SetupError('Database lama tidak ada atau nama baru sudah dipakai.')
            sessions = admin.execute('SELECT count(*) FROM pg_stat_activity WHERE datname=%s', (OLD_NAME,)).fetchone()[0]
            if sessions: raise SetupError(f'Masih ada {sessions} koneksi ke database lama. Tutup koneksi backend dan DBeaver lalu ulangi.')
            admin.execute(sql.SQL('ALTER DATABASE {} RENAME TO {}').format(sql.Identifier(OLD_NAME),sql.Identifier(NEW_NAME)))
            renamed = True
            # Pastikan akun aplikasi tetap dapat masuk sebelum mengubah konfigurasi.
            with psycopg.connect(host=dev.host or 'localhost',port=dev.port or 5432,dbname=NEW_NAME,user=dev.username,password=dev.password,connect_timeout=5) as check:
                actual = check.execute('SELECT current_database()').fetchone()[0]
                if actual != NEW_NAME: raise SetupError('Nama database yang terhubung tidak sesuai.')
            replace_atomically(original, updated)
            renamed = False
            print('Selesai: database aktif bernama newbie_stocks; konfigurasi test dinonaktifkan.')
    except (psycopg.Error, OSError, SetupError, KeyboardInterrupt) as exc:
        if renamed:
            try:
                with psycopg.connect(dbname='postgres', autocommit=True, **params) as rollback:
                    count = rollback.execute('SELECT count(*) FROM pg_stat_activity WHERE datname=%s',(NEW_NAME,)).fetchone()[0]
                    if count: raise SetupError('Database baru sedang memiliki koneksi.')
                    rollback.execute(sql.SQL('ALTER DATABASE {} RENAME TO {}').format(sql.Identifier(NEW_NAME),sql.Identifier(OLD_NAME)))
                print('Nama database dikembalikan ke nama lama.', file=sys.stderr)
            except (psycopg.Error, OSError, SetupError):
                print('Rollback nama database gagal; periksa nama database dan .env sebelum menjalankan aplikasi.', file=sys.stderr)
        message = str(exc) if isinstance(exc, SetupError) else 'Proses gagal; periksa akses administrator dan koneksi PostgreSQL.'
        raise SystemExit(message) from None

if __name__ == '__main__':
    main()
