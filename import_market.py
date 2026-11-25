"""Impor data historis OHLCV CSV dan perbarui snapshot indikator."""
import argparse
import csv
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
from sqlalchemy import text
from app.db.connection import get_engine
from app.modules.market.repository import refresh_indicator_snapshot

parser = argparse.ArgumentParser(description="Impor OHLCV historis dari sumber yang diizinkan pengguna.")
parser.add_argument("file", type=Path, help="CSV: symbol,market_date,close_price,source,source_timestamp; OHLCV opsional")
args = parser.parse_args()
rows = []
with args.file.open(encoding="utf-8-sig", newline="") as file:
    for number, row in enumerate(csv.DictReader(file), start=2):
        try:
            symbol = row["symbol"].strip().upper()
            source = row["source"].strip()
            market_date = date.fromisoformat(row["market_date"].strip())
            close_price = Decimal(row["close_price"].strip())
            timestamp = datetime.fromisoformat(row["source_timestamp"].strip().replace("Z", "+00:00"))
            if not re.fullmatch(r"[A-Z0-9.^-]{1,16}", symbol) or not source or len(source) > 100:
                raise ValueError("simbol atau sumber tidak valid")
            if not close_price.is_finite() or close_price <= 0 or close_price >= Decimal("1000000000000000000") or close_price.as_tuple().exponent < -6:
                raise ValueError("close_price harus positif, maksimal 18 digit sebelum koma dan 6 desimal")
            if timestamp.utcoffset() is None:
                raise ValueError("source_timestamp harus menyertakan zona waktu")
            values = {}
            for field in ("open_price", "high_price", "low_price", "volume"):
                raw = (row.get(field) or "").strip()
                values[field] = Decimal(raw) if raw else None
                value = values[field]
                if value is not None and (not value.is_finite() or value < 0 or value >= Decimal("1000000000000000000") or value.as_tuple().exponent < (-4 if field == "volume" else -6)):
                    raise ValueError(f"{field} tidak valid")
            ohlc = [values[k] for k in ("open_price", "high_price", "low_price")]
            if any(v is not None for v in ohlc) and any(v is None for v in ohlc):
                raise ValueError("open_price, high_price, dan low_price harus diisi bersama")
            if all(v is not None for v in ohlc):
                if min(ohlc) <= 0 or values["high_price"] < max(values["open_price"], close_price) or values["low_price"] > min(values["open_price"], close_price):
                    raise ValueError("rentang OHLC tidak konsisten")
            rows.append({"symbol": symbol, "market_date": market_date, "close_price": close_price, "source": source,
                         "source_timestamp": timestamp, **values})
            if len(rows) > 10000:
                raise ValueError("maksimal 10000 baris per impor")
        except (KeyError, ValueError, InvalidOperation) as exc:
            raise SystemExit(f"Baris {number} tidak valid: {exc}") from None
if not rows:
    raise SystemExit("CSV kosong atau tidak memiliki baris data")

pairs = {(row["symbol"], row["source"]) for row in rows}
with get_engine().begin() as connection:
    inserted = 0
    for row in rows:
        result = connection.execute(text("""INSERT INTO market_close
            (symbol,market_date,open_price,high_price,low_price,close_price,volume,source,source_timestamp,data_status)
            VALUES (:symbol,:market_date,:open_price,:high_price,:low_price,:close_price,:volume,:source,:source_timestamp,'historical')
            ON CONFLICT (symbol,market_date,source) DO UPDATE SET
                open_price=COALESCE(market_close.open_price,EXCLUDED.open_price),
                high_price=COALESCE(market_close.high_price,EXCLUDED.high_price),
                low_price=COALESCE(market_close.low_price,EXCLUDED.low_price),
                volume=COALESCE(market_close.volume,EXCLUDED.volume)
            WHERE (market_close.open_price IS NULL AND EXCLUDED.open_price IS NOT NULL)
               OR (market_close.volume IS NULL AND EXCLUDED.volume IS NOT NULL)"""), row)
        inserted += result.rowcount
    refreshed = sum(1 for symbol, source in pairs if refresh_indicator_snapshot(connection, symbol, source))
print(f"{inserted} baris ditambahkan atau dilengkapi; {len(rows) - inserted} duplikat dilewati atau tidak berubah; {refreshed} snapshot indikator diperbarui.")
