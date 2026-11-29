"""Import operator-downloaded public IDX EOD summary CSV/XLSX files.

This importer does not fetch or scrape IDX. It stores summary fields separately
from market_close because the public summary is not a complete OHLC bar.
"""
import argparse
import csv
import re
import sys
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlparse

from sqlalchemy import text
from app.db.connection import get_engine

ALIASES = {
    "symbol": {"symbol", "ticker", "kode saham", "kode_saham", "kode emiten"},
    "market_date": {"market_date", "date", "tanggal", "tanggal perdagangan", "trade date"},
    "open_price": {"open", "open price", "pembukaan", "harga pembukaan"},
    "high_price": {"high", "high price", "tertinggi", "harga tertinggi"},
    "low_price": {"low", "low price", "terendah", "harga terendah"},
    "close_price": {"close", "close price", "penutupan", "harga penutupan", "terakhir"},
    "change_value": {"change", "change value", "perubahan", "selisih"},
    "volume": {"volume", "volume saham", "jumlah saham"},
    "transaction_value": {"value", "transaction value", "nilai", "nilai transaksi"},
    "frequency": {"frequency", "freq", "frekuensi"},
}


def normalize_header(value):
    return re.sub(r"\s+", " ", str(value or "").strip().casefold().replace("_", " "))


def parse_decimal(value, field):
    if value is None or str(value).strip() in ("", "-", "—", "N/A"):
        return None
    if isinstance(value, (int, float, Decimal)):
        number = Decimal(str(value))
    else:
        raw = str(value).strip().replace("Rp", "").replace("%", "").replace(" ", "")
        raw = re.sub(r"[^0-9,.-]", "", raw)
        if "," in raw and "." in raw:
            # Indonesian export commonly uses dot thousands and comma decimals.
            raw = raw.replace(".", "").replace(",", ".")
        elif "," in raw:
            raw = raw.replace(",", ".")
        elif raw.count(".") > 1:
            raw = raw.replace(".", "")
        try:
            number = Decimal(raw)
        except InvalidOperation:
            raise ValueError(f"Nilai {field} tidak valid: {value!r}") from None
    if not number.is_finite() or (number < 0 and field != "change_value"):
        raise ValueError(f"Nilai {field} harus finite" + ("." if field == "change_value" else " dan tidak negatif"))
    return number


def parse_date(value, fallback):
    if value in (None, ""):
        return fallback
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Tanggal perdagangan tidak valid: {value!r}")


def read_rows(path):
    if path.suffix.lower() == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            sample = handle.read(8192)
            handle.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            except csv.Error:
                dialect = csv.excel
            rows = list(csv.reader(handle, dialect))
        return rows
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook
        workbook = load_workbook(path, read_only=True, data_only=True)
        try:
            for sheet in workbook.worksheets:
                rows = [list(row) for row in sheet.iter_rows(values_only=True)]
                for row in rows[:30]:
                    headers = {normalize_header(value) for value in row}
                    if headers.intersection(ALIASES["symbol"]):
                        return rows
        finally:
            workbook.close()
        return []
    raise ValueError("Format input harus CSV, XLSX, atau XLSM")


def parse_file(path, fallback_date):
    rows = read_rows(path)
    header_index = None
    indexes = {}
    for i, row in enumerate(rows[:30]):
        normalized = [normalize_header(v) for v in row]
        candidate = {}
        for field, aliases in ALIASES.items():
            candidate[field] = next((j for j, name in enumerate(normalized) if name in aliases), None)
        if candidate["symbol"] is not None:
            header_index, indexes = i, candidate
            break
    if header_index is None:
        raise ValueError("Header kode saham/ticker tidak ditemukan pada 30 baris pertama")
    output, rejected = [], []
    for line, row in enumerate(rows[header_index + 1:], start=header_index + 2):
        try:
            def cell(field):
                idx = indexes[field]
                return row[idx] if idx is not None and idx < len(row) else None
            symbol = str(cell("symbol") or "").strip().upper().removesuffix(".JK")
            if not symbol:
                continue
            if not re.fullmatch(r"[A-Z0-9.^-]{1,16}", symbol):
                raise ValueError("Kode saham tidak valid")
            market_date = parse_date(cell("market_date"), fallback_date)
            if market_date is None:
                raise ValueError("Tanggal perdagangan tidak tersedia; gunakan --date YYYY-MM-DD")
            values = {field: parse_decimal(cell(field), field) for field in (
                "open_price", "high_price", "low_price", "close_price", "change_value",
                "volume", "transaction_value", "frequency",
            )}
            high, low, close = values["high_price"], values["low_price"], values["close_price"]
            volume = values["volume"]
            transaction_value = values["transaction_value"]
            frequency = values["frequency"]
            # Zero in the workbook is a missing opening price, including on
            # some rows where other trading fields are populated.
            if values["open_price"] == Decimal("0"):
                values["open_price"] = None
            no_trades = all(value in (None, Decimal("0")) for value in (volume, transaction_value, frequency))
            # IDX exports zero high/low sentinels for issuers with no trades.
            # Preserve the reported close, but never treat those zeros as traded prices.
            if no_trades and high == Decimal("0") and low == Decimal("0"):
                high = low = None
                values["high_price"] = values["low_price"] = None
                if close == Decimal("0"):
                    close = None
                    values["close_price"] = None
            if close is None and not (no_trades and high is None and low is None):
                raise ValueError("Harga penutupan wajib tersedia untuk saham yang diperdagangkan")
            if high is not None and low is not None and high < low:
                raise ValueError("Harga tertinggi lebih kecil dari terendah")
            if close is not None and high is not None and close > high:
                raise ValueError("Penutupan melebihi harga tertinggi")
            if close is not None and low is not None and close < low:
                raise ValueError("Penutupan di bawah harga terendah")
            freq = values["frequency"]
            if freq is not None and freq != freq.to_integral_value():
                raise ValueError("Frekuensi harus bilangan bulat")
            output.append({
                "symbol": symbol, "market_date": market_date,
                **values, "frequency": int(freq) if freq is not None else None,
            })
        except (ValueError, TypeError) as exc:
            rejected.append((line, str(exc)))
    if not output:
        missing_date = next((reason for _, reason in rejected if "--date" in reason), None)
        if missing_date:
            raise ValueError(missing_date)
        return output, rejected
    return output, rejected


def main():
    parser = argparse.ArgumentParser(description="Import file ringkasan saham BEI yang diunduh manual.")
    parser.add_argument("input_file", type=Path)
    parser.add_argument("--date", type=date.fromisoformat, help="Tanggal perdagangan YYYY-MM-DD jika file tidak memiliki kolom tanggal")
    parser.add_argument("--source-url", default="https://www.idx.co.id/id/data-pasar/ringkasan-perdagangan/ringkasan-saham")
    parser.add_argument("--dry-run", action="store_true", help="Validasi dan tampilkan ringkasan tanpa koneksi database")
    args = parser.parse_args()
    if not args.input_file.is_file():
        parser.error("File input tidak ditemukan")
    parsed_url = urlparse(args.source_url)
    if parsed_url.scheme != "https" or not parsed_url.hostname or not (parsed_url.hostname == "idx.co.id" or parsed_url.hostname.endswith(".idx.co.id")):
        parser.error("--source-url harus berasal dari domain resmi idx.co.id")
    try:
        rows, rejected = parse_file(args.input_file, args.date)
    except (OSError, ValueError, ImportError) as exc:
        parser.error(str(exc))
    if not rows:
        parser.error("Tidak ada baris BEI EOD valid; periksa format file dan alasan penolakan.")
    weekend_dates = sorted({row["market_date"] for row in rows if row["market_date"].weekday() >= 5})
    if weekend_dates:
        parser.error("Sabtu dan Minggu adalah hari libur bursa; import ditolak untuk tanggal: " + ", ".join(day.isoformat() for day in weekend_dates))
    print(f"Valid: {len(rows)} baris; ditolak: {len(rejected)} baris; tanggal: {min(r['market_date'] for r in rows)} s.d. {max(r['market_date'] for r in rows)}")
    for line, reason in rejected[:30]:
        print(f"Baris {line}: {reason}", file=sys.stderr)
    if args.dry_run:
        print("DRY-RUN: tidak ada koneksi database atau perubahan data.")
        return
    fetched_at = datetime.now(timezone.utc)
    with get_engine().begin() as connection:
        for row in rows:
            connection.execute(text("""
                INSERT INTO bei_eod_summary
                    (symbol,market_date,open_price,high_price,low_price,close_price,change_value,
                     volume,transaction_value,frequency,source,source_url,fetched_at)
                VALUES
                    (:symbol,:market_date,:open_price,:high_price,:low_price,:close_price,:change_value,
                     :volume,:transaction_value,:frequency,'bei.public.eod',:source_url,:fetched_at)
                ON CONFLICT (symbol,market_date,source) DO UPDATE SET
                    open_price=COALESCE(EXCLUDED.open_price, bei_eod_summary.open_price),
                    high_price=EXCLUDED.high_price, low_price=EXCLUDED.low_price,
                    close_price=EXCLUDED.close_price, change_value=EXCLUDED.change_value,
                    volume=EXCLUDED.volume, transaction_value=EXCLUDED.transaction_value,
                    frequency=EXCLUDED.frequency, source_url=EXCLUDED.source_url,
                    fetched_at=EXCLUDED.fetched_at
            """), {**row, "source_url": args.source_url, "fetched_at": fetched_at})
    print(f"Import selesai: {len(rows)} baris diproses; {len(rejected)} baris ditolak.")


if __name__ == "__main__":
    main()
