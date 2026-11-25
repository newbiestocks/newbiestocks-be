"""Worker terpisah untuk sinkronisasi OHLCV harian Api.co.id."""
import argparse
import re
import subprocess
import sys
import time
from datetime import datetime, timezone

from sqlalchemy import text

from app.db.connection import get_engine

SOURCE = "api.co.id"


def claim_run():
    """Kunci sederhana di provider_sync agar satu worker tidak saling menimpa."""
    with get_engine().begin() as connection:
        row = connection.execute(text("""
            INSERT INTO provider_sync(provider, last_attempt, status)
            VALUES (:provider, now(), 'running')
            ON CONFLICT (provider) DO UPDATE
            SET last_attempt = now(), status = 'running'
            WHERE provider_sync.status <> 'running'
               OR provider_sync.last_attempt < now() - INTERVAL '5 minutes'
            RETURNING provider
        """), {"provider": SOURCE}).first()
        return row is not None


def finish_run(success):
    with get_engine().begin() as connection:
        if success:
            connection.execute(text("""
                UPDATE provider_sync
                SET status='ok', last_success=now()
                WHERE provider=:provider
            """), {"provider": SOURCE})
        else:
            connection.execute(text("""
                UPDATE provider_sync SET status='failed'
                WHERE provider=:provider
            """), {"provider": SOURCE})


def sync_symbols(symbols, max_pages):
    if not claim_run():
        print("Sinkronisasi Api.co.id lain masih berjalan; siklus ini dilewati.", flush=True)
        return False
    command = [
        sys.executable, "-m", "scripts.market.sync_market", *symbols,
        "--max-pages", str(max_pages),
    ]
    try:
        result = subprocess.run(command, check=False)
        success = result.returncode == 0
    except OSError as exc:
        print(f"Gagal menjalankan modul scripts.market.sync_market ({type(exc).__name__}).", flush=True)
        success = False
    finish_run(success)
    return success


def main():
    parser = argparse.ArgumentParser(
        description="Worker OHLCV harian. Jalankan satu instance terkelola."
    )
    parser.add_argument("symbols", nargs="+", help="Ticker eksplisit, contoh BBCA BBRI")
    parser.add_argument(
        "--interval-minutes", type=int, default=1440,
        help="Jeda antar-siklus; minimal 60 menit (default 1440/24 jam)",
    )
    parser.add_argument(
        "--max-pages", type=int, default=1,
        help="Maksimum halaman per ticker pada setiap siklus (default 1)",
    )
    parser.add_argument(
        "--run-once", action="store_true",
        help="Jalankan satu siklus lalu berhenti",
    )
    args = parser.parse_args()

    symbols = list(dict.fromkeys(item.strip().upper() for item in args.symbols))
    if any(not re.fullmatch(r"[A-Z0-9.^-]{1,16}", symbol) for symbol in symbols):
        parser.error("Ticker tidak valid")
    if len(symbols) > 50:
        parser.error("Maksimum 50 ticker per worker untuk menjaga kuota API")
    if args.interval_minutes < 60:
        parser.error("Interval minimum 60 menit; default harian 1440 menit")
    if not 1 <= args.max_pages <= 20:
        parser.error("--max-pages harus antara 1 dan 20")

    print(
        f"Worker Api.co.id aktif untuk {', '.join(symbols)}; "
        f"interval={args.interval_minutes} menit; max_pages={args.max_pages}.",
        flush=True,
    )
    while True:
        stamp = datetime.now(timezone.utc).isoformat()
        print(f"{stamp} memulai siklus sinkronisasi.", flush=True)
        sync_symbols(symbols, args.max_pages)
        if args.run_once:
            break
        try:
            time.sleep(args.interval_minutes * 60)
        except KeyboardInterrupt:
            print("Worker Api.co.id dihentikan.", flush=True)
            break


if __name__ == "__main__":
    main()
