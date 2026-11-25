"""Orchestrate the nightly free-source collection and signal publication.

Collectors run before signals. Partial provider failures are reported; the signal
engine still publishes NO SIGNAL for symbols without fresh/valid observations.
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
    now = datetime.now(WIB)
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return max(1, int((target - now).total_seconds()))


def run_command(command, label):
    print(f"\n=== {label} ===", flush=True)
    result = subprocess.run(command, check=False)
    print(f"{label}: {'OK' if result.returncode == 0 else 'GAGAL'} (exit={result.returncode})", flush=True)
    return result.returncode == 0


def run_pipeline(args):
    python = sys.executable
    base = [python, "-m"]
    results = []
    universe_command = base + ["scripts.market.sync_free_universe", str(args.universe_csv)]
    if args.source_url:
        universe_command += ["--source-url", args.source_url]
    results.append(run_command(universe_command, "IDX universe + Yahoo Finance OHLCV"))

    if args.gdelt_query:
        results.append(run_command(base + ["scripts.news.sync_news", args.gdelt_query], "GDELT news"))
    for feed in args.feed:
        results.append(run_command(base + ["scripts.news.sync_rss", "--feed", feed], f"RSS/Atom {feed}"))

    results.append(run_command(base + ["scripts.market.publish_market_intelligence"], "Market Intelligence signals"))
    succeeded = sum(1 for item in results if item)
    print(f"Pipeline selesai: {succeeded}/{len(results)} tahapan berhasil. Periksa log tiap provider; kegagalan data tidak boleh diganti data buatan.")
    return all(results)


def main():
    parser = argparse.ArgumentParser(description="Pipeline nightly Market Intelligence: universe, OHLCV, berita, sinyal.")
    parser.add_argument("--universe-csv", required=True, type=Path, help="CSV universe emiten BEI resmi dan terbaru.")
    parser.add_argument("--source-url", help="URL sumber resmi IDX untuk provenance universe.")
    parser.add_argument("--gdelt-query", default="Indonesia saham", help="Query berita GDELT; string kosong untuk melewati.")
    parser.add_argument("--feed", action="append", default=[], help="RSS/Atom HTTPS yang boleh digunakan; dapat diulang.")
    parser.add_argument("--schedule", action="store_true", help="Jalankan pipeline setiap hari pada jadwal WIB.")
    parser.add_argument("--hour", type=int, default=20, help="Jam mulai pipeline WIB (default 20).")
    parser.add_argument("--minute", type=int, default=45, help="Menit mulai pipeline WIB (default 45).")
    args = parser.parse_args()
    if not args.universe_csv.is_file():
        parser.error(f"CSV universe tidak ditemukan: {args.universe_csv}")
    if not 0 <= args.hour <= 23 or not 0 <= args.minute <= 59:
        parser.error("Waktu pipeline tidak valid.")
    if args.schedule:
        print(f"Pipeline nightly aktif; mulai setiap hari pukul {args.hour:02d}:{args.minute:02d} WIB.")
        while True:
            delay = wait_seconds(args.hour, args.minute)
            print(f"Menunggu {delay} detik hingga siklus berikutnya.", flush=True)
            try:
                time.sleep(delay)
                run_pipeline(args)
            except KeyboardInterrupt:
                print("Pipeline nightly dihentikan.")
                break
    else:
        run_pipeline(args)


if __name__ == "__main__":
    main()
