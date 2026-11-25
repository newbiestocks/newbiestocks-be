"""Impor harga penutupan historis CSV dari sumber yang diizinkan pengguna."""
import argparse
import csv
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
from sqlalchemy import text
from app.db.connection import get_engine

parser = argparse.ArgumentParser(description="Impor data historis secara lokal tanpa menimpa observasi lama.")
parser.add_argument("file", type=Path, help="CSV dengan symbol,market_date,close_price,source,source_timestamp")
args = parser.parse_args()
rows = []  # Semua baris divalidasi sebelum transaksi dimulai.
with args.file.open(encoding="utf-8-sig", newline="") as file:
    for number, row in enumerate(csv.DictReader(file), start=2):
        try:
            symbol = row["symbol"].strip().upper()
            source = row["source"].strip()
            market_date = date.fromisoformat(row["market_date"].strip())
            price = Decimal(row["close_price"].strip())
            timestamp = datetime.fromisoformat(row["source_timestamp"].strip().replace("Z", "+00:00"))
            if not re.fullmatch(r"[A-Z0-9.^-]{1,16}", symbol) or not source or len(source) > 100:
                raise ValueError("simbol atau sumber tidak valid")
            if not price.is_finite() or price <= 0 or price >= Decimal("1000000000000000000") or price.as_tuple().exponent < -6:
                raise ValueError("harga harus positif, maksimal 18 digit sebelum koma dan 6 desimal")
            if timestamp.utcoffset() is None:
                raise ValueError("source_timestamp harus menyertakan zona waktu")
            rows.append({"symbol": symbol, "market_date": market_date, "close_price": price, "source": source, "source_timestamp": timestamp})
            if len(rows) > 10000:
                raise ValueError("maksimal 10000 baris per impor")
        except (KeyError, ValueError, InvalidOperation) as exc:
            raise SystemExit(f"Baris {number} tidak valid: {exc}") from None
if not rows:
    raise SystemExit("CSV kosong atau tidak memiliki baris data")
with get_engine().begin() as connection:
    inserted = 0
    for row in rows:
        result = connection.execute(text("INSERT INTO market_close(symbol, market_date, close_price, source, source_timestamp, data_status) VALUES (:symbol, :market_date, :close_price, :source, :source_timestamp, 'historical') ON CONFLICT (symbol, market_date, source) DO NOTHING"), row)
        inserted += result.rowcount
print(f"{inserted} baris ditambahkan; {len(rows) - inserted} duplikat dilewati.")
