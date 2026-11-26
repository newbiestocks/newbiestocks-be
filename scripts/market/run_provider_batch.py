"""Resilient per-symbol nightly OHLCV sync runner.

This runner never enables a provider or changes recap data. API.co.id remains
opt-in and must be explicitly enabled for a run. Each ticker is isolated so a
single provider failure does not prevent later symbols from being attempted.
"""
import argparse
import json
import re
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import text

from app.db.connection import get_engine
from app.core.redaction import provider_diagnostic
from scripts.market.sync_free_universe import read_symbols

API_SOURCE = "api.co.id"
YAHOO_SOURCE = "yahoo.finance"


class BatchAlreadyRunning(RuntimeError):
    pass


@contextmanager
def batch_lock():
    """Keep one batch per database across hosts and manual invocations."""
    with get_engine().connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
        acquired = connection.execute(text("SELECT pg_try_advisory_lock(hashtextextended('newbiestocks-provider-batch', 0))")).scalar_one()
        if not acquired:
            raise BatchAlreadyRunning('Batch provider lain masih berjalan.')
        try:
            yield
        finally:
            connection.execute(text("SELECT pg_advisory_unlock(hashtextextended('newbiestocks-provider-batch', 0))"))


def read_active_symbols():
    """Load the already-imported active issuer universe from PostgreSQL."""
    with get_engine().connect() as connection:
        rows = connection.execute(text("""
            SELECT symbol FROM idx_issuer_universe
            WHERE is_active = TRUE
            ORDER BY symbol
        """)).scalars().all()
    return list(rows)


def run_symbol(symbol, source, max_pages, allow_yahoo, retries, retry_delay, timeout_seconds=900):
    command = [
        sys.executable, "-m", "scripts.market.sync_market", symbol,
        "--source", source, "--incremental", "--max-pages", str(max_pages),
    ]
    if allow_yahoo:
        command.append("--allow-unofficial-yahoo")

    attempts = []
    for attempt in range(1, retries + 2):
        try:
            result = subprocess.run(command, text=True, capture_output=True, check=False, timeout=timeout_seconds)
            attempt_result = {
                "attempt": attempt,
                "exit_code": result.returncode,
                "stdout": provider_diagnostic(result.stdout) if result.stdout else "",
                "stderr": provider_diagnostic(result.stderr) if result.stderr else "",
            }
            attempts.append(attempt_result)
            if result.returncode == 0:
                return {"symbol": symbol, "status": "ok", "attempts": attempts}
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout or ""
            stderr = exc.stderr or ""
            if isinstance(stdout, bytes):
                stdout = stdout.decode("utf-8", errors="replace")
            if isinstance(stderr, bytes):
                stderr = stderr.decode("utf-8", errors="replace")
            attempts.append({
                "attempt": attempt,
                "exit_code": None,
                "timed_out": True,
                "stdout": provider_diagnostic(stdout) if stdout else "",
                "stderr": (provider_diagnostic(stderr) + "\n" if stderr else "") + f"Timeout after {timeout_seconds} seconds",
            })
        except OSError as exc:
            attempts.append({
                "attempt": attempt,
                "exit_code": None,
                "stdout": "",
                "stderr": f"Subprocess failed ({type(exc).__name__}); details withheld",
            })
        if attempt <= retries:
            time.sleep(retry_delay * attempt)
    return {"symbol": symbol, "status": "failed", "attempts": attempts}


def main():
    parser = argparse.ArgumentParser(
        description="Sinkronisasi OHLCV incremental per emiten dengan isolasi kegagalan."
    )
    parser.add_argument("universe_file", nargs="?", type=Path,
                        help="Opsional: CSV/XLSX universe resmi; tanpa file memakai master emiten aktif di database.")
    parser.add_argument("--source", choices=(API_SOURCE, YAHOO_SOURCE), default=API_SOURCE)
    parser.add_argument("--enable-api-co-id", action="store_true",
                        help="Persetujuan eksplisit untuk memakai kuota API.co.id pada run ini.")
    parser.add_argument("--allow-unofficial-yahoo", action="store_true",
                        help="Opt-in Yahoo untuk riset/personal; bukan sumber resmi atau feed redistribusi.")
    parser.add_argument("--max-symbols", type=int, default=0,
                        help="Batasi jumlah ticker untuk uji coba; 0 berarti semua simbol file.")
    parser.add_argument("--expected-symbol-count", type=int,
                        help="Jumlah emiten aktif yang diharapkan; hentikan proses jika universe berubah.")
    parser.add_argument("--max-pages", type=int, default=1)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--retry-delay-seconds", type=float, default=5.0)
    parser.add_argument("--symbol-timeout-seconds", type=int, default=900,
                        help="Batas waktu satu ticker sebelum dihentikan dan dicoba ulang.")
    parser.add_argument("--pause-seconds", type=float, default=1.0)
    parser.add_argument("--report", type=Path, default=Path("data/reports/nightly-provider-sync.json"))
    args = parser.parse_args()

    if args.universe_file and not args.universe_file.is_file():
        parser.error(f"Universe tidak ditemukan: {args.universe_file}")
    if args.source == API_SOURCE and not args.enable_api_co_id:
        parser.error("API.co.id tetap nonaktif. Tambahkan --enable-api-co-id hanya setelah menyetujui penggunaan kuota.")
    if args.source == YAHOO_SOURCE and not args.allow_unofficial_yahoo:
        parser.error("Yahoo nonaktif secara default; gunakan --allow-unofficial-yahoo setelah meninjau ketentuannya.")
    if not 1 <= args.max_pages <= 20:
        parser.error("--max-pages harus 1–20")
    if args.max_symbols < 0 or args.retries < 0 or args.retry_delay_seconds < 0 or args.pause_seconds < 0 or args.symbol_timeout_seconds <= 0:
        parser.error("Batas simbol, retry, dan jeda tidak boleh negatif")
    if args.expected_symbol_count is not None and args.expected_symbol_count <= 0:
        parser.error("--expected-symbol-count harus lebih besar dari nol")

    try:
        symbols = read_symbols(args.universe_file) if args.universe_file else read_active_symbols()
    except Exception as exc:
        parser.error(f"Universe emiten tidak dapat dibaca ({type(exc).__name__}); detail disembunyikan.")
    if not symbols:
        parser.error("Universe kosong. Impor master emiten resmi terlebih dahulu.")
    universe_count = len(symbols)
    if args.expected_symbol_count is not None and universe_count != args.expected_symbol_count:
        parser.error(
            f"Jumlah universe berubah: ditemukan {universe_count}, "
            f"diharapkan {args.expected_symbol_count}. Periksa master emiten sebelum sync."
        )
    normalized_symbols = [str(symbol).strip().upper() for symbol in symbols]
    if any(not re.fullmatch(r"[A-Z0-9.-]{1,20}", symbol) for symbol in normalized_symbols):
        parser.error("Universe berisi kode emiten kosong atau berformat tidak valid.")
    if len(set(normalized_symbols)) != len(normalized_symbols):
        parser.error("Universe berisi kode emiten duplikat; perbaiki master sebelum sync.")
    symbols = normalized_symbols
    if args.max_symbols:
        symbols = symbols[:args.max_symbols]
    try:
        with batch_lock():
            run_batch(args, symbols, universe_count)
    except Exception as exc:
        parser.exit(1, f"Batch tidak dapat dijalankan ({type(exc).__name__}); detail disembunyikan.\n")


def run_batch(args, symbols, universe_count):
    results = []
    total = len(symbols)
    started_at = datetime.now(timezone.utc)
    universe_label = str(args.universe_file) if args.universe_file else "idx_issuer_universe (database)"
    print(f"Mulai sync {total} ticker dari {universe_label}; source={args.source}; retries={args.retries}.", flush=True)

    for index, symbol in enumerate(symbols, start=1):
        print(f"[{index}/{total}] {symbol}", flush=True)
        result = run_symbol(
            symbol, args.source, args.max_pages, args.allow_unofficial_yahoo,
            args.retries, args.retry_delay_seconds, args.symbol_timeout_seconds,
        )
        results.append(result)
        print(f"{symbol}: {result['status']}", flush=True)
        if index < total:
            time.sleep(args.pause_seconds)

    succeeded = sum(item["status"] == "ok" for item in results)
    failed = total - succeeded
    report = {
        "started_at": started_at.isoformat(),
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "source": args.source,
        "universe": universe_label,
        "universe_count": universe_count,
        "selected_count": total,
        "expected_symbol_count": args.expected_symbol_count,
        "total": total,
        "succeeded": succeeded,
        "failed": failed,
        "results": results,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    temporary_report = args.report.with_name(args.report.name + ".tmp")
    temporary_report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary_report.replace(args.report)
    print(f"Selesai: {succeeded}/{total} berhasil; {failed} gagal. Laporan: {args.report}", flush=True)
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
