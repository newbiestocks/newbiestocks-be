"""Generate the nightly Market Intelligence snapshot from stored, validated data.

This scheduler does not fetch prices, train models, backtest, or place orders.
Run data collectors first; missing/stale data is explicitly published as NO SIGNAL.
"""
import argparse
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.modules.market.intelligence import publish_daily

WIB = ZoneInfo("Asia/Jakarta")


def seconds_until_publication(hour, minute):
    now = datetime.now(WIB)
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return max(1, int((target - now).total_seconds()))


def run_once(symbols=None, sources=None):
    rows = publish_daily(symbols=symbols, sources=sources or ["bei.public.eod"])
    counts = {key: sum(1 for row in rows if row["signal"] == key)
              for key in ("BUY", "HOLD", "SELL", "NO SIGNAL")}
    print("Market Intelligence selesai: " + ", ".join(f"{key}={value}" for key, value in counts.items()))
    print(f"Total simbol/sumber diproses: {len(rows)}. Semua hasil disimpan beserta tanggal dan provenance sumber.")
    return rows


def main():
    parser = argparse.ArgumentParser(description="Publikasi sinyal Market Intelligence berbasis data tersimpan.")
    parser.add_argument("--symbol", action="append", help="Batasi ke simbol tertentu; dapat diulang.")
    parser.add_argument("--source", action="append", help="Batasi ke provider tertentu; dapat diulang.")
    parser.add_argument("--schedule", action="store_true", help="Jalankan berulang setiap hari pada waktu WIB.")
    parser.add_argument("--hour", type=int, default=20, help="Jam publikasi WIB (default 20).")
    parser.add_argument("--minute", type=int, default=45, help="Menit publikasi WIB (default 45).")
    args = parser.parse_args()
    if not 0 <= args.hour <= 23 or not 0 <= args.minute <= 59:
        parser.error("Waktu publikasi tidak valid.")
    symbols = list(dict.fromkeys(s.strip().upper() for s in args.symbol or []))
    sources = list(dict.fromkeys(s.strip() for s in args.source or []))
    if args.schedule:
        print(f"Scheduler Market Intelligence aktif; publikasi harian pukul {args.hour:02d}:{args.minute:02d} WIB.")
        while True:
            delay = seconds_until_publication(args.hour, args.minute)
            print(f"Menunggu {delay} detik hingga jadwal publikasi berikutnya.", flush=True)
            try:
                time.sleep(delay)
                run_once(symbols or None, sources or None)
            except KeyboardInterrupt:
                print("Scheduler dihentikan.")
                break
    else:
        run_once(symbols or None, sources or None)


if __name__ == "__main__":
    main()
