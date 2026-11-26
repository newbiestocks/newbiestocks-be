"""Orchestrate daily collection before the configured nightly signal publication.

The collection window starts after the IDX session. Publication waits until the
configured WIB target; if collection runs late, publication follows collection
completion rather than publishing before the latest available data is stored.
"""
import argparse
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

WIB = ZoneInfo("Asia/Jakarta")


def wait_seconds(hour, minute):
    """Seconds until the next occurrence of a local wall-clock time."""
    now = datetime.now(WIB)
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return max(1, int((target - now).total_seconds()))


def seconds_until_today(hour, minute):
    """Seconds until today's target; zero when the target has already passed."""
    now = datetime.now(WIB)
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return max(0, int((target - now).total_seconds()))


def run_command(command, label):
    print(f"\n=== {label} ===", flush=True)
    result = subprocess.run(command, check=False)
    print(f"{label}: {'OK' if result.returncode == 0 else 'GAGAL'} (exit={result.returncode})", flush=True)
    return result.returncode == 0


def collect_sources(args):
    """Import issuer universe and collect configured news; Yahoo prices are explicit opt-in only."""
    python = sys.executable
    base = [python, "-m"]
    results = []
    universe_command = base + ["scripts.market.sync_free_universe", str(args.universe_csv)]
    if args.source_url:
        universe_command += ["--source-url", args.source_url]
    if args.allow_unofficial_yahoo:
        universe_command += ["--allow-unofficial-yahoo"]
        collection_label = "IDX universe + Yahoo Finance OHLCV (unofficial; research/personal opt-in)"
    else:
        universe_command += ["--universe-only"]
        collection_label = "IDX official issuer universe only (price sync skipped)"
    results.append(run_command(universe_command, collection_label))

    if args.api_symbol:
        api_command = base + ["scripts.market.sync_market", *args.api_symbol, "--source", "api.co.id", "--incremental", "--max-pages", str(args.api_max_pages)]
        results.append(run_command(api_command, f"Api.co.id Daily OHLCV ({len(args.api_symbol)} simbol; incremental)"))

    if args.gdelt_query:
        results.append(run_command(base + ["scripts.news.sync_news", args.gdelt_query], "GDELT news"))
    for feed in args.feed:
        results.append(run_command(base + ["scripts.news.sync_rss", "--feed", feed], f"RSS/Atom {feed}"))

    succeeded = sum(1 for item in results if item)
    print(f"Pengumpulan selesai: {succeeded}/{len(results)} tahapan berhasil. Kegagalan provider tidak boleh diganti data buatan.", flush=True)
    return all(results)


def publish_signals():
    return run_command(
        [sys.executable, "-m", "scripts.market.publish_market_intelligence"],
        "Market Intelligence signals",
    )


def run_pipeline(args):
    """One-shot mode: collect all configured sources, then publish immediately."""
    collection_ok = collect_sources(args)
    publication_ok = publish_signals()
    return collection_ok and publication_ok


def run_scheduled_cycle(args):
    """Collect after the session, then publish at/after the configured night target."""
    collection_ok = collect_sources(args)
    delay = seconds_until_today(args.hour, args.minute)
    if delay:
        print(
            f"Pengumpulan selesai sebelum target publikasi; menunggu {delay} detik "
            f"hingga {args.hour:02d}:{args.minute:02d} WIB.",
            flush=True,
        )
        time.sleep(delay)
    else:
        print(
            f"Pengumpulan melewati target {args.hour:02d}:{args.minute:02d} WIB; "
            "publikasi dilakukan segera setelah pengumpulan selesai.",
            flush=True,
        )
    publication_ok = publish_signals()
    return collection_ok and publication_ok


def main():
    parser = argparse.ArgumentParser(description="Pipeline Market Intelligence: pengumpulan setelah sesi dan publikasi malam.")
    parser.add_argument("--universe-csv", required=True, type=Path, help="CSV universe emiten BEI resmi dan terbaru.")
    parser.add_argument("--source-url", help="URL sumber resmi IDX untuk provenance universe.")
    parser.add_argument("--allow-unofficial-yahoo", action="store_true", help="Opt-in sinkronisasi harga Yahoo hanya untuk riset/penggunaan personal; bukan persetujuan redistribusi multi-user.")
    parser.add_argument("--api-symbol", action="append", default=[], help="Simbol yang dikoleksi dari Api.co.id Daily secara incremental; ulangi argumen untuk beberapa simbol. Setiap halaman memakai hit API.")
    parser.add_argument("--api-max-pages", type=int, default=1, help="Batas halaman Api.co.id per simbol pada setiap siklus (1–20; default 1).")
    parser.add_argument("--gdelt-query", default="Indonesia saham", help="Query berita GDELT; string kosong untuk melewati.")
    parser.add_argument("--feed", action="append", default=[], help="RSS/Atom HTTPS yang boleh digunakan; dapat diulang.")
    parser.add_argument("--schedule", action="store_true", help="Jalankan pengumpulan dan publikasi setiap hari pada jadwal WIB.")
    parser.add_argument("--collection-hour", type=int, default=17, help="Jam mulai pengumpulan setelah sesi WIB (default 17).")
    parser.add_argument("--collection-minute", type=int, default=0, help="Menit mulai pengumpulan WIB (default 00).")
    parser.add_argument("--hour", type=int, default=20, help="Jam target publikasi WIB (default 20).")
    parser.add_argument("--minute", type=int, default=45, help="Menit target publikasi WIB (default 45).")
    args = parser.parse_args()

    if not args.universe_csv.is_file():
        parser.error(f"CSV universe tidak ditemukan: {args.universe_csv}")
    if not (0 <= args.collection_hour <= 23 and 0 <= args.hour <= 23
            and 0 <= args.collection_minute <= 59 and 0 <= args.minute <= 59):
        parser.error("Waktu pengumpulan/publikasi tidak valid.")
    if not 1 <= args.api_max_pages <= 20:
        parser.error("--api-max-pages harus antara 1 dan 20")
    args.api_symbol = list(dict.fromkeys(symbol.strip().upper() for symbol in args.api_symbol))
    if any(not symbol or len(symbol) > 16 or not symbol.replace(".", "").replace("-", "").isalnum() for symbol in args.api_symbol):
        parser.error("Kode pada --api-symbol tidak valid")
    if (args.collection_hour, args.collection_minute) >= (args.hour, args.minute):
        parser.error("Waktu mulai pengumpulan harus lebih awal daripada target publikasi.")

    if args.schedule:
        print(
            f"Pipeline aktif; pengumpulan {args.collection_hour:02d}:{args.collection_minute:02d} WIB, "
            f"target publikasi {args.hour:02d}:{args.minute:02d} WIB setiap hari.",
            flush=True,
        )
        while True:
            delay = wait_seconds(args.collection_hour, args.collection_minute)
            print(f"Menunggu {delay} detik hingga pengumpulan berikutnya.", flush=True)
            try:
                time.sleep(delay)
                run_scheduled_cycle(args)
            except KeyboardInterrupt:
                print("Pipeline nightly dihentikan.")
                break
    else:
        run_pipeline(args)


if __name__ == "__main__":
    main()
