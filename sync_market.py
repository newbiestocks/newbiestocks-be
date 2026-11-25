"""Sinkronisasi OHLCV harian dari API Saham Indonesia (Api.co.id).

Data provider bukan data resmi BEI. Jalankan manual dan perhatikan kuota API.
"""
import argparse
import re
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import text

from app.core.config import get_settings
from app.db.connection import get_engine
from app.modules.market.repository import refresh_indicator_snapshot

BASE_URL = "https://use.api.co.id"
SOURCE = "api.co.id (split-adjusted)"
JAKARTA = ZoneInfo("Asia/Jakarta")


def parse_args():
    parser = argparse.ArgumentParser(description="Sinkronisasi OHLCV harian IDX dari Api.co.id.")
    parser.add_argument("--symbols", required=True, help="Daftar ticker dipisahkan koma, contoh BBCA,BBRI,TLKM")
    parser.add_argument("--from", dest="date_from", required=True, type=date.fromisoformat, help="Tanggal awal YYYY-MM-DD")
    parser.add_argument("--to", dest="date_to", type=date.fromisoformat,
                        default=datetime.now(JAKARTA).date() - timedelta(days=1),
                        help="Tanggal akhir YYYY-MM-DD; default kemarin WIB agar tidak mengambil candle berjalan")
    return parser.parse_args()


def decimal_value(value, field, *, positive=False, scale=6):
    if value is None:
        raise ValueError(f"Field {field} kosong dari provider")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"Field {field} bukan angka valid") from None
    if not result.is_finite() or (positive and result <= 0) or result < 0 or result >= Decimal("1000000000000000000"):
        raise ValueError(f"Field {field} di luar rentang")
    if result.as_tuple().exponent < -scale:
        raise ValueError(f"Field {field} melebihi {scale} angka desimal")
    return result


def parse_source_timestamp(meta):
    raw = meta.get("as_of")
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Provider tidak menyertakan data.meta.as_of; sinkronisasi dihentikan agar provenance tidak direkayasa")
    try:
        value = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("Format data.meta.as_of dari provider tidak valid") from None
    if value.utcoffset() is None:
        raise ValueError("data.meta.as_of provider tidak memiliki zona waktu")
    return value.astimezone(timezone.utc)


def fetch_symbol(client, api_key, symbol, date_from, date_to):
    endpoint = f"{BASE_URL}/idx/v2/chart/daily/{symbol}"
    cursor = None
    bars = {}
    pages = 0

    while True:
        params = {
            "timeframe": "1d",
            "from": date_from.isoformat(),
            "to": date_to.isoformat(),
            "order": "asc",
        }
        if cursor:
            params["cursor"] = cursor
        response = client.get(endpoint, params=params, headers={"x-api-co-id": api_key})
        if response.status_code == 429:
            raise RuntimeError(f"Kuota/rate limit provider tercapai saat mengambil {symbol} (HTTP 429)")
        if response.status_code in (401, 402):
            raise RuntimeError(f"API key tidak valid atau paket tidak mengizinkan endpoint Daily (HTTP {response.status_code})")
        response.raise_for_status()

        try:
            payload = response.json()
        except ValueError:
            raise RuntimeError(f"Provider mengembalikan JSON tidak valid untuk {symbol}") from None
        if not isinstance(payload, dict) or payload.get("is_success") is not True:
            message = payload.get("message", "respons provider gagal") if isinstance(payload, dict) else "respons provider tidak valid"
            raise RuntimeError(f"Gagal mengambil {symbol}: {str(message)[:200]}")

        envelope = payload.get("data")
        if not isinstance(envelope, dict):
            raise RuntimeError(f"Struktur data provider tidak valid untuk {symbol}")
        items = envelope.get("data")
        meta = envelope.get("meta")
        if not isinstance(items, list) or not isinstance(meta, dict):
            raise RuntimeError(f"Struktur data/meta provider tidak valid untuk {symbol}")
        source_timestamp = parse_source_timestamp(meta)

        for item in items:
            if not isinstance(item, dict):
                raise RuntimeError(f"Bar harian provider tidak valid untuk {symbol}")
            raw_date = item.get("date")
            if not isinstance(raw_date, str):
                raise RuntimeError(f"Tanggal bar kosong untuk {symbol}")
            try:
                market_date = date.fromisoformat(raw_date[:10])
            except ValueError:
                raise RuntimeError(f"Tanggal bar tidak valid untuk {symbol}: {raw_date}") from None
            if market_date < date_from or market_date > date_to:
                continue
            open_price = decimal_value(item.get("open"), "open", positive=True)
            high_price = decimal_value(item.get("high"), "high", positive=True)
            low_price = decimal_value(item.get("low"), "low", positive=True)
            close_price = decimal_value(item.get("close"), "close", positive=True)
            volume = decimal_value(item.get("volume"), "volume", scale=4)
            if high_price < max(open_price, close_price) or low_price > min(open_price, close_price) or high_price < low_price:
                raise RuntimeError(f"Rentang OHLC tidak konsisten untuk {symbol} pada {market_date}")
            bars[market_date] = {
                "symbol": symbol,
                "market_date": market_date,
                "open_price": open_price,
                "high_price": high_price,
                "low_price": low_price,
                "close_price": close_price,
                "volume": volume,
                "source": SOURCE,
                "source_timestamp": source_timestamp,
            }

        pages += 1
        if pages > 100:
            raise RuntimeError(f"Pagination provider melebihi 100 halaman untuk {symbol}; hentikan untuk melindungi kuota")
        next_cursor = meta.get("cursor")
        if not next_cursor:
            break
        if not isinstance(next_cursor, str) or next_cursor == cursor:
            raise RuntimeError(f"Cursor provider tidak valid/berulang untuk {symbol}")
        cursor = next_cursor

    return list(bars.values()), pages


def main():
    args = parse_args()
    if args.date_from > args.date_to:
        raise SystemExit("Tanggal --from tidak boleh melebihi --to")
    symbols = list(dict.fromkeys(part.strip().upper() for part in args.symbols.split(",") if part.strip()))
    if not symbols or len(symbols) > 100:
        raise SystemExit("Masukkan 1–100 simbol yang valid")
    if any(not re.fullmatch(r"[A-Z0-9.^-]{1,16}", symbol) for symbol in symbols):
        raise SystemExit("Daftar simbol mengandung ticker yang tidak valid")

    api_key = get_settings().market_data_api_key
    if not api_key:
        raise SystemExit("DEVELOPMENT_MARKET_DATA_API_KEY belum diisi di newbiestocks-be/.env")

    all_rows = []
    total_pages = 0
    try:
        with httpx.Client(timeout=httpx.Timeout(25.0, connect=8.0), follow_redirects=False) as client:
            for symbol in symbols:
                rows, pages = fetch_symbol(client, api_key, symbol, args.date_from, args.date_to)
                all_rows.extend(rows)
                total_pages += pages
                print(f"{symbol}: {len(rows)} bar historis diterima ({pages} request).")
    except (httpx.HTTPError, RuntimeError, ValueError) as exc:
        raise SystemExit(f"Sinkronisasi dibatalkan sebelum menulis database: {exc}") from None

    if not all_rows:
        print("Provider tidak mengembalikan bar pada rentang tanggal tersebut. Database tidak diubah.")
        return

    pairs = {(row["symbol"], row["source"]) for row in all_rows}
    with get_engine().begin() as connection:
        for row in all_rows:
            connection.execute(text("""INSERT INTO market_close
                (symbol,market_date,open_price,high_price,low_price,close_price,volume,source,source_timestamp,data_status)
                VALUES (:symbol,:market_date,:open_price,:high_price,:low_price,:close_price,:volume,:source,:source_timestamp,'historical')
                ON CONFLICT (symbol,market_date,source) DO UPDATE SET
                    open_price=EXCLUDED.open_price,
                    high_price=EXCLUDED.high_price,
                    low_price=EXCLUDED.low_price,
                    close_price=EXCLUDED.close_price,
                    volume=EXCLUDED.volume,
                    source_timestamp=EXCLUDED.source_timestamp,
                    fetched_at=now(),
                    data_status='historical'
                WHERE EXCLUDED.source_timestamp >= market_close.source_timestamp"""), row)
        refreshed = sum(1 for symbol, source in pairs if refresh_indicator_snapshot(connection, symbol, source))

    print(f"Selesai: {len(all_rows)} bar provider diproses dari {len(symbols)} simbol; {total_pages} request berhasil; {refreshed} snapshot indikator diperbarui.")
    print(f"Sumber: {SOURCE} (data pihak ketiga); status data: historical. Tidak ada klaim realtime.")


if __name__ == "__main__":
    main()
