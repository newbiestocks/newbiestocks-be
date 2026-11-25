"""Worker sinkronisasi GDELT yang dijalankan terpisah dan dihentikan dengan Ctrl+C."""
import argparse
import time
from datetime import datetime, timezone
from scripts.news.sync_news import SyncError, sync_once

def main():
    parser = argparse.ArgumentParser(description='Worker berita; jalankan hanya pada satu proses terkelola.')
    parser.add_argument('--query', default='Indonesia saham', help='Query GDELT')
    parser.add_argument('--interval-minutes', type=int, default=15, help='Jeda antarsinkronisasi, minimal 5 menit')
    args = parser.parse_args()
    if args.interval_minutes < 5:
        parser.error('Interval minimum adalah 5 menit')
    if not 2 <= len(args.query.strip()) <= 200:
        parser.error('Query harus 2–200 karakter')
    print('Worker berita aktif. Tekan Ctrl+C untuk berhenti.', flush=True)
    try:
        while True:
            try:
                inserted, valid = sync_once(args.query)
                message = f'{inserted} artikel baru dari {valid} hasil valid'
            except SyncError as exc:
                message = str(exc)
            print(f'{datetime.now(timezone.utc).isoformat()} {message}', flush=True)
            time.sleep(args.interval_minutes * 60)  # Satu proses worker, tidak dijalankan oleh web request.
    except KeyboardInterrupt:
        print('Worker berita dihentikan.', flush=True)

if __name__ == '__main__':
    main()
