"""Impor observasi fundamental dari CSV dengan provenance dan validasi ketat."""
import argparse
import csv
from collections import Counter
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import re
from pathlib import Path
from urllib.parse import urlsplit

METRICS = {
    "revenue", "net_income", "assets", "liabilities", "equity", "eps",
    "per", "pbv", "roe", "der", "revenue_growth", "earnings_growth", "dividend",
}
REQUIRED_COLUMNS = {
    "symbol", "fiscal_period", "metric", "value", "unit",
    "source", "source_url", "available_at",
}
OPTIONAL_COLUMNS = {"fetched_at"}
MAX_VALUE = Decimal("1000000000000000000")
MAX_ROWS = 10000


def parse_timestamp(raw, field, row_number):
    try:
        value = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        raise ValueError(f"baris {row_number}: {field} harus ISO-8601") from None
    if value.utcoffset() is None:
        raise ValueError(f"baris {row_number}: {field} wajib menyertakan zona waktu")
    return value


def parse_csv(path, expected_source=None):
    rows = []
    seen = {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        headers = set(reader.fieldnames or [])
        missing = REQUIRED_COLUMNS - headers
        unknown = headers - REQUIRED_COLUMNS - OPTIONAL_COLUMNS
        if missing:
            raise ValueError("kolom wajib tidak ada: " + ", ".join(sorted(missing)))
        if unknown:
            raise ValueError("kolom tidak dikenal: " + ", ".join(sorted(unknown)))

        for number, raw in enumerate(reader, start=2):
            try:
                symbol = raw["symbol"].strip().upper()
                metric = raw["metric"].strip().lower()
                period = date.fromisoformat(raw["fiscal_period"].strip())
                value = Decimal(raw["value"].strip())
                unit = raw["unit"].strip()
                source = raw["source"].strip()
                url = raw["source_url"].strip()
                parsed_url = urlsplit(url)
                available_at = parse_timestamp(raw["available_at"], "available_at", number)
                fetched_raw = (raw.get("fetched_at") or "").strip()
                fetched_at = parse_timestamp(fetched_raw, "fetched_at", number) if fetched_raw else None

                if not re.fullmatch(r"[A-Z0-9.^-]{1,16}", symbol):
                    raise ValueError("simbol tidak valid")
                if metric not in METRICS:
                    raise ValueError(f"metrik tidak didukung: {metric}")
                if period > date.today():
                    raise ValueError("periode fiskal tidak boleh di masa depan")
                if not value.is_finite() or value.copy_abs() >= MAX_VALUE or value.as_tuple().exponent < -6:
                    raise ValueError("nilai maksimal 18 digit sebelum koma dan 6 desimal")
                if not unit or len(unit) > 40:
                    raise ValueError("unit wajib diisi dan maksimal 40 karakter")
                if not source or len(source) > 100:
                    raise ValueError("label sumber wajib diisi dan maksimal 100 karakter")
                if expected_source and source != expected_source:
                    raise ValueError(f"label sumber harus sama dengan --source {expected_source!r}")
                if (
                    any(char.isspace() or ord(char) < 32 for char in url)
                    or parsed_url.scheme not in ("http", "https")
                    or not parsed_url.hostname
                    or parsed_url.username is not None
                    or parsed_url.password is not None
                    or len(url) > 2048
                ):
                    raise ValueError("URL sumber wajib berupa URL HTTP(S) yang valid")
                now = datetime.now(timezone.utc)
                if available_at > now:
                    raise ValueError("available_at tidak boleh di masa depan")
                if fetched_at and fetched_at < available_at:
                    raise ValueError("fetched_at tidak boleh lebih awal dari available_at")
                if fetched_at and fetched_at > now:
                    raise ValueError("fetched_at tidak boleh di masa depan")

                row = {
                    "symbol": symbol,
                    "fiscal_period": period,
                    "metric": metric,
                    "value": value,
                    "unit": unit,
                    "source": source,
                    "source_url": url,
                    "available_at": available_at,
                }
                if fetched_at:
                    row["fetched_at"] = fetched_at

                key = (symbol, period, metric, source, available_at)
                previous = seen.get(key)
                if previous is not None:
                    comparable_previous = {k: v for k, v in previous.items() if k != "fetched_at"}
                    comparable_current = {k: v for k, v in row.items() if k != "fetched_at"}
                    if comparable_previous != comparable_current:
                        raise ValueError("baris duplikat memiliki nilai atau provenance yang berbeda")
                    continue
                seen[key] = row
                rows.append(row)
                if len(rows) > MAX_ROWS:
                    raise ValueError(f"maksimal {MAX_ROWS} observasi per impor")
            except (KeyError, ValueError, InvalidOperation, TypeError, AttributeError) as exc:
                raise ValueError(f"baris {number} tidak valid: {exc}") from None

    if not rows:
        raise ValueError("CSV kosong atau tidak memiliki observasi unik")
    return rows


def summarize(rows):
    by_source = Counter(row["source"] for row in rows)
    by_metric = Counter(row["metric"] for row in rows)
    return {
        "rows": len(rows),
        "sources": dict(sorted(by_source.items())),
        "metrics": dict(sorted(by_metric.items())),
        "symbols": len({row["symbol"] for row in rows}),
        "period_start": min(row["fiscal_period"] for row in rows).isoformat(),
        "period_end": max(row["fiscal_period"] for row in rows).isoformat(),
        "available_from": min(row["available_at"] for row in rows).isoformat(),
        "available_until": max(row["available_at"] for row in rows).isoformat(),
        "rows_with_explicit_fetched_at": sum("fetched_at" in row for row in rows),
    }


def insert_rows(rows):
    from sqlalchemy import text
    from app.db.connection import get_engine

    insert_with_fetch = text("""
        INSERT INTO stock_fundamental
            (symbol,fiscal_period,metric,value,unit,source,source_url,available_at,fetched_at)
        VALUES
            (:symbol,:fiscal_period,:metric,:value,:unit,:source,:source_url,:available_at,:fetched_at)
        ON CONFLICT (symbol,fiscal_period,metric,source,available_at) DO NOTHING
    """)
    insert_default_fetch = text("""
        INSERT INTO stock_fundamental
            (symbol,fiscal_period,metric,value,unit,source,source_url,available_at)
        VALUES
            (:symbol,:fiscal_period,:metric,:value,:unit,:source,:source_url,:available_at)
        ON CONFLICT (symbol,fiscal_period,metric,source,available_at) DO NOTHING
    """)
    inserted = 0
    with get_engine().begin() as connection:
        for row in rows:
            if "fetched_at" in row:
                result = connection.execute(insert_with_fetch, row)
            else:
                result = connection.execute(insert_default_fetch, row)
            inserted += result.rowcount
    return inserted


def main():
    parser = argparse.ArgumentParser(
        description="Validasi dan impor fundamental dari CSV dengan provenance."
    )
    parser.add_argument("file", type=Path, help="CSV laporan fundamental")
    parser.add_argument("--source", help="Wajibkan semua baris memakai satu label sumber")
    parser.add_argument("--dry-run", action="store_true", help="Validasi dan tampilkan ringkasan tanpa menulis database")
    args = parser.parse_args()

    try:
        rows = parse_csv(args.file, args.source)
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from None

    summary = summarize(rows)
    print("Validasi CSV berhasil.")
    print(f"Observasi unik : {summary['rows']}")
    print(f"Jumlah emiten  : {summary['symbols']}")
    print(f"Periode fiskal : {summary['period_start']} sampai {summary['period_end']}")
    print(f"Tersedia sejak : {summary['available_from']} sampai {summary['available_until']}")
    print(f"Sumber         : {summary['sources']}")
    print(f"Metrik         : {summary['metrics']}")
    print(f"Fetched_at CSV : {summary['rows_with_explicit_fetched_at']} dari {summary['rows']}")

    if args.dry_run:
        print("DRY RUN: tidak ada koneksi atau perubahan database.")
        return

    inserted = insert_rows(rows)
    print(f"Impor selesai: {inserted} observasi baru; {len(rows) - inserted} sudah tercatat (dilewati).")


if __name__ == "__main__":
    main()
