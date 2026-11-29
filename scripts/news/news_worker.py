"""Worker sinkronisasi GDELT yang dijalankan terpisah dan dihentikan dengan Ctrl+C."""
import argparse
import time
from datetime import datetime, timezone
from scripts.news.sync_news import SyncError, sync_once
from app.modules.news.rss import sync_feed
from app.modules.news.sources import configured_feeds

def collect(feeds, query=None):
    messages = []
    succeeded = 0
    # RSS is primary; a supplementary provider failure must not block RSS.
    for feed in feeds:
        try:
            inserted, valid, provider = sync_feed(feed)
            messages.append(f'{provider}: {inserted} baru/{valid} valid')
            succeeded += 1
        except Exception as exc:
            messages.append(f'RSS gagal ({type(exc).__name__})')
    if query:
        try:
            inserted, valid = sync_once(query)
            messages.append(f'GDELT: {inserted} baru/{valid} valid')
            succeeded += 1
        except SyncError as exc:
            messages.append(f'GDELT: {exc}')
    return succeeded, ' | '.join(messages)


def main():
    parser = argparse.ArgumentParser(description='Worker berita; satu proses terkelola, RSS utama dan GDELT pelengkap.')
    parser.add_argument('--query', default='Indonesia (stock OR stocks OR economy)', help='Query GDELT (pencarian terjemahan Inggris)')
    parser.add_argument('--interval-minutes', type=int, default=15)
    parser.add_argument('--feed', action='append', default=[], help='Override daftar RSS dari config/news_sources.json')
    parser.add_argument('--skip-gdelt', action='store_true', help='Hanya sumber RSS')
    parser.add_argument('--once', action='store_true', help='Satu siklus lalu berhenti')
    args = parser.parse_args()
    if args.interval_minutes < 5:
        parser.error('Interval minimum adalah 5 menit')
    if not args.skip_gdelt and not 2 <= len(args.query.strip()) <= 200:
        parser.error('Query harus 2-200 karakter')
    feeds = args.feed or configured_feeds()
    if not feeds and args.skip_gdelt:
        parser.error('Tidak ada sumber berita aktif')
    try:
        while True:
            succeeded, message = collect(feeds, None if args.skip_gdelt else args.query)
            print(f'{datetime.now(timezone.utc).isoformat()} {message}', flush=True)
            if args.once:
                if not succeeded:
                    raise SystemExit(1)
                return
            time.sleep(args.interval_minutes * 60)
    except KeyboardInterrupt:
        print('Worker berita dihentikan.', flush=True)


if __name__ == '__main__':
    main()
