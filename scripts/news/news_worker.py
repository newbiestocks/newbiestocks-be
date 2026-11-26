"""Worker sinkronisasi GDELT yang dijalankan terpisah dan dihentikan dengan Ctrl+C."""
import argparse
import time
from datetime import datetime, timezone
from scripts.news.sync_news import SyncError, sync_once
from scripts.news.sync_rss import sync_feed

def main():
    parser = argparse.ArgumentParser(description='Worker berita; jalankan hanya pada satu proses terkelola.')
    parser.add_argument('--query', default='Indonesia saham', help='Query GDELT')
    parser.add_argument('--interval-minutes', type=int, default=15, help='Jeda antarsinkronisasi, minimal 5 menit')
    parser.add_argument('--feed', action='append', default=[], help='URL RSS/Atom HTTPS; dapat diulang untuk mengaktifkan feed')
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
                message = f'GDELT: {inserted} artikel baru dari {valid} hasil valid'
            except SyncError as exc:
                message = f'GDELT: {exc}'
            for feed in args.feed:
                try:
                    feed_inserted, feed_valid, provider = sync_feed(feed)
                    message += f' | {provider}: {feed_inserted} baru/{feed_valid} valid'
                except Exception as exc:
                    message += f' | RSS gagal ({type(exc).__name__})'
            print(f'{datetime.now(timezone.utc).isoformat()} {message}', flush=True)
            time.sleep(args.interval_minutes * 60)  # Satu proses worker, tidak dijalankan oleh web request.
    except KeyboardInterrupt:
        print('Worker berita dihentikan.', flush=True)

if __name__ == '__main__':
    main()
