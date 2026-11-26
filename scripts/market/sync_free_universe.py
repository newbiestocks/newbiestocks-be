"""Import an explicitly supplied IDX issuer file (CSV/XLSX); Yahoo OHLCV is optional research-only.

The input must be obtained from an authorized/public IDX source. This runner never
invents symbols or silently falls back to another provider.
"""
import argparse
import csv
import re
import subprocess
import sys
import time
from pathlib import Path
from datetime import date, datetime, timedelta

from sqlalchemy import text

from app.db.connection import get_engine

SYMBOL_COLUMNS = ("symbol", "ticker", "kode_emiten", "kode emiten", "kode_saham", "kode saham", "kode saham (ticker)", "kode")
NAME_COLUMNS = ("issuer_name", "nama_emiten", "nama emiten", "nama_perusahaan", "nama perusahaan", "company_name", "nama")
BOARD_COLUMNS = ("listing_board", "papan_pencatatan", "papan pencatatan", "board", "papan")
LISTING_DATE_COLUMNS = ("listing_date", "tanggal_pencatatan", "tanggal pencatatan", "listing date")
SHARES_COLUMNS = ("listed_shares", "saham", "jumlah_saham", "jumlah saham", "shares")

MONTHS_ID = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "mei": 5, "jun": 6,
    "jul": 7, "agu": 8, "agt": 8, "sep": 9, "okt": 10, "nov": 11, "des": 12,
}


def parse_listing_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raw = " ".join(str(value or "").strip().split())
    if not raw:
        return None
    for pattern in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(raw, pattern).date()
        except ValueError:
            pass
    parts = raw.casefold().replace(".", "").split()
    if len(parts) == 3 and parts[1][:3] in MONTHS_ID:
        try:
            return date(int(parts[2]), MONTHS_ID[parts[1][:3]], int(parts[0]))
        except ValueError:
            return None
    return None


def parse_listed_shares(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value) if value >= 0 else None
    digits = re.sub(r"[^0-9]", "", str(value).strip())
    return int(digits) if digits else None


def _normalize_headers(headers):
    return {
        str(value).strip().casefold(): index
        for index, value in enumerate(headers)
        if value is not None and str(value).strip()
    }


def _column_indexes(headers):
    normalized = _normalize_headers(headers)
    symbol = next((normalized[name] for name in SYMBOL_COLUMNS if name in normalized), None)
    if symbol is None:
        return None
    return {
        "symbol": symbol,
        "issuer_name": next((normalized[name] for name in NAME_COLUMNS if name in normalized), None),
        "listing_board": next((normalized[name] for name in BOARD_COLUMNS if name in normalized), None),
        "listing_date": next((normalized[name] for name in LISTING_DATE_COLUMNS if name in normalized), None),
        "listed_shares": next((normalized[name] for name in SHARES_COLUMNS if name in normalized), None),
    }


def _issuer_rows(rows, columns, issuers):
    for row in rows:
        raw_value = row[columns["symbol"]] if columns["symbol"] < len(row) else None
        raw = str(raw_value or "").strip().upper()
        if not raw:
            continue
        symbol = raw.removesuffix(".JK")
        if not re.fullmatch(r"[A-Z0-9.^-]{1,16}", symbol):
            print(f"Lewati kode tidak valid: {raw}", file=sys.stderr)
            continue
        issuer = issuers.setdefault(symbol, {
            "symbol": symbol, "issuer_name": "", "listing_board": "",
            "listing_date": None, "listed_shares": None,
        })
        def cell(field):
            index = columns[field]
            return row[index] if index is not None and index < len(row) else None
        if not issuer["issuer_name"] and cell("issuer_name") is not None:
            issuer["issuer_name"] = " ".join(str(cell("issuer_name")).split())[:255]
        if not issuer["listing_board"] and cell("listing_board") is not None:
            issuer["listing_board"] = " ".join(str(cell("listing_board")).split())[:80]
        if issuer["listing_date"] is None:
            issuer["listing_date"] = parse_listing_date(cell("listing_date"))
        if issuer["listed_shares"] is None:
            issuer["listed_shares"] = parse_listed_shares(cell("listed_shares"))


def read_issuers(path: Path):
    """Read and deduplicate issuer identity fields from CSV or Excel."""
    suffix = path.suffix.casefold()
    issuers = {}
    if suffix == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            rows = list(reader)
        header_index = next((i for i, row in enumerate(rows[:20]) if _column_indexes(row)), None)
        if header_index is None:
            raise ValueError("Header CSV tidak ditemukan. Pastikan ada kolom Kode Saham/Ticker.")
        columns = _column_indexes(rows[header_index])
        _issuer_rows(rows[header_index + 1:], columns, issuers)
    elif suffix in (".xlsx", ".xlsm"):
        try:
            from openpyxl import load_workbook
        except ImportError as exc:
            raise ValueError("Dukungan Excel membutuhkan openpyxl. Install dependensi dari requirements.txt.") from exc
        workbook = load_workbook(path, read_only=True, data_only=True)
        try:
            for worksheet in workbook.worksheets:
                header = None
                header_row = None
                for row_number, row in enumerate(worksheet.iter_rows(min_row=1, max_row=30, values_only=True), start=1):
                    candidate = _column_indexes(row)
                    if candidate:
                        header, header_row = candidate, row_number
                        break
                if header is None:
                    continue
                rows = worksheet.iter_rows(min_row=header_row + 1, values_only=True)
                _issuer_rows(rows, header, issuers)
                if issuers:
                    break
        finally:
            workbook.close()
    else:
        raise ValueError("Format file tidak didukung. Gunakan .csv, .xlsx, atau .xlsm.")
    if not issuers:
        raise ValueError("Tidak ada kode saham valid. Periksa sheet dan header file (Kode Saham/Ticker).")
    return list(issuers.values())


def read_symbols(path: Path):
    """Compatibility helper for callers that need ticker codes only."""
    return [item["symbol"] for item in read_issuers(path)]


def main():
    parser = argparse.ArgumentParser(description="Impor master emiten IDX dari CSV/Excel; sinkronisasi Yahoo hanya opsional untuk riset personal.")
    parser.add_argument("input_file", type=Path, help="CSV/XLSX daftar emiten BEI yang diperoleh dari sumber resmi")
    parser.add_argument("--from", dest="start", help="Tanggal awal YYYY-MM-DD; default 1 tahun")
    parser.add_argument("--to", dest="end", help="Tanggal akhir inklusif YYYY-MM-DD; default hari ini")
    parser.add_argument("--limit", type=int, default=0, help="Batasi jumlah simbol untuk percobaan manual; 0 = semua")
    parser.add_argument("--dry-run", action="store_true", help="Tampilkan jumlah/kode tanpa request provider atau perubahan database")
    parser.add_argument("--source-url", help="URL halaman/file resmi IDX asal data untuk provenance")
    parser.add_argument("--universe-only", action="store_true", help="Impor master emiten saja tanpa mengambil harga dari Yahoo Finance")
    parser.add_argument("--allow-unofficial-yahoo", action="store_true", help="Izinkan Yahoo Finance untuk riset/penggunaan personal setelah meninjau ketentuan; bukan persetujuan redistribusi multi-user")
    parser.add_argument("--pause-seconds", type=float, default=1.5, help="Jeda antar-emiten untuk menjaga batas request provider (default 1.5 detik)")
    args = parser.parse_args()

    if not args.input_file.is_file():
        parser.error(f"File universe tidak ditemukan: {args.input_file}")
    try:
        all_issuers = read_issuers(args.input_file)
        all_symbols = [item["symbol"] for item in all_issuers]
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        parser.error(str(exc))
    if args.limit < 0:
        parser.error("--limit tidak boleh negatif")
    if not 0 <= args.pause_seconds <= 30:
        parser.error("--pause-seconds harus 0–30")
    symbols = all_symbols[:args.limit] if args.limit else all_symbols
    if not symbols:
        parser.error("Tidak ada kode saham valid pada file universe.")

    price_mode = "dilewati (universe-only)" if args.universe_only else "yahoo.finance (opt-in diminta)" if args.allow_unofficial_yahoo else "belum dipilih (butuh opt-in)"
    print(f"Universe: {args.input_file}; {len(all_symbols)} simbol unik; diproses={len(symbols)}; harga={price_mode}.")
    if args.dry_run:
        print(", ".join(symbols))
        return
    if not args.universe_only and not args.allow_unofficial_yahoo:
        parser.error("Sinkronisasi harga Yahoo dinonaktifkan secara default. Gunakan --universe-only untuk master emiten, atau --allow-unofficial-yahoo hanya untuk riset/penggunaan personal setelah meninjau ketentuan sumber.")

    with get_engine().begin() as connection:
        if not args.limit:
            connection.execute(text("UPDATE idx_issuer_universe SET is_active=FALSE"))
        for issuer in all_issuers:
            connection.execute(text("""INSERT INTO idx_issuer_universe
                (symbol,issuer_name,listing_board,listing_date,listed_shares,source_url,is_active,imported_at)
                VALUES (:symbol,:issuer_name,:listing_board,:listing_date,:listed_shares,:source_url,TRUE,now())
                ON CONFLICT (symbol) DO UPDATE SET
                    issuer_name=COALESCE(NULLIF(EXCLUDED.issuer_name,''),idx_issuer_universe.issuer_name),
                    listing_board=COALESCE(NULLIF(EXCLUDED.listing_board,''),idx_issuer_universe.listing_board),
                    listing_date=COALESCE(EXCLUDED.listing_date,idx_issuer_universe.listing_date),
                    listed_shares=COALESCE(EXCLUDED.listed_shares,idx_issuer_universe.listed_shares),
                    source_url=COALESCE(EXCLUDED.source_url,idx_issuer_universe.source_url),
                    is_active=TRUE,imported_at=now()"""), {**issuer, "source_url": args.source_url})

    if args.universe_only:
        print(f"Master emiten diperbarui: {len(all_symbols)} simbol aktif; sinkronisasi harga dilewati.")
        return

    with get_engine().begin() as connection:
        connection.execute(text("""INSERT INTO provider_sync(provider,last_attempt,status)
            VALUES ('yahoo.finance',now(),'running')
            ON CONFLICT (provider) DO UPDATE SET last_attempt=now(),status='running'"""))

    succeeded, failed = 0, []
    for index, symbol in enumerate(symbols, start=1):
        command = [sys.executable, "-m", "scripts.market.sync_market", symbol, "--source", "yahoo.finance", "--allow-unofficial-yahoo"]
        start_date = args.start
        if not start_date:
            with get_engine().connect() as connection:
                latest_date = connection.execute(text("""SELECT max(market_date) FROM market_close
                    WHERE symbol=:symbol AND source='yahoo.finance'"""), {"symbol": symbol}).scalar()
            if latest_date:
                start_date = (latest_date - timedelta(days=7)).isoformat()
        if start_date:
            command.extend(["--from", start_date])
        if args.end:
            command.extend(["--to", args.end])
        print(f"[{index}/{len(symbols)}] {symbol}", flush=True)
        result = subprocess.run(command, check=False)
        if result.returncode == 0:
            succeeded += 1
        else:
            failed.append(symbol)
            print("Batch dihentikan setelah kegagalan provider agar tidak terus mengirim request.", file=sys.stderr)
            break
        if index < len(symbols) and args.pause_seconds:
            time.sleep(args.pause_seconds)

    with get_engine().begin() as connection:
        connection.execute(text("""UPDATE provider_sync SET status=:status,
            last_success=CASE WHEN :succeeded > 0 THEN now() ELSE last_success END
            WHERE provider='yahoo.finance'"""), {"status": "ok" if not failed else "failed", "succeeded": succeeded})

    processed = succeeded + len(failed)
    print(f"Selesai: berhasil={succeeded}; gagal={len(failed)}; diproses={processed}; total={len(symbols)}.")
    if failed:
        print("Simbol gagal: " + ", ".join(failed))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
