"""Sinkronisasi berita GDELT secara eksplisit, terpisah dari request browser."""
import argparse
import sys
import httpx
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from app.modules.news import gdelt, repository

class SyncError(Exception):
    """Pesan sinkronisasi yang aman ditampilkan."""

def sync_once(query):
    if not 2 <= len(query.strip()) <= 200:
        raise SyncError('Query harus 2–200 karakter')
    try:
        claimed = repository.claim_sync()
    except (SQLAlchemyError, ValidationError):
        raise SyncError('Database tidak siap untuk sinkronisasi.') from None
    if not claimed:
        raise SyncError('Sinkronisasi masih berjalan atau terlalu cepat; tunggu lalu coba lagi.')
    try:
        articles = gdelt.fetch_articles(query)
        inserted = repository.store_articles(articles)
    except (httpx.HTTPError, ValueError, UnicodeError, SQLAlchemyError) as exc:
        try:
            repository.mark_failure()  # Histori lama tidak dihapus ketika provider gagal.
        except SQLAlchemyError:
            pass  # Jangan tampilkan detail koneksi database.
        if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code == 429:
            raise SyncError('GDELT membatasi permintaan (HTTP 429); tunggu jadwal berikutnya.') from None
        raise SyncError(f'Sinkronisasi gagal ({type(exc).__name__}); periksa jaringan atau query.') from None
    return inserted, len(articles)

def main():
    parser = argparse.ArgumentParser(description='Indeks judul dan tautan GDELT (tanpa isi artikel).')
    parser.add_argument('query', help='Kata pencarian GDELT, misalnya Indonesia saham')
    args = parser.parse_args()
    try:
        inserted, valid = sync_once(args.query)
    except SyncError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1) from None
    print(f'{inserted} artikel baru disimpan dari {valid} hasil valid. Sumber: The GDELT Project.')

if __name__ == '__main__':
    main()
