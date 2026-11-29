"""Sinkronisasi OHLCV historis dari provider yang dipilih ke PostgreSQL."""
import argparse
from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from sqlalchemy import text

from app.db.connection import get_engine
from app.modules.market.providers.api_co_id import ApiCoIdError, fetch_daily as fetch_api_daily
from app.core.redaction import provider_diagnostic, suppress_untrusted_provider_logs
from app.modules.market.providers.yahoo_finance import YahooFinanceError, fetch_daily as fetch_yahoo_daily
from app.modules.market.repository import refresh_indicator_snapshot
from app.modules.market.quota import ApiCoIdQuotaExceeded, get_api_co_id_usage

SOURCE = "api.co.id"
YAHOO_SOURCE = "yahoo.finance"
WIB = ZoneInfo("Asia/Jakarta")


def decimal_value(value, field):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"Field {field} bukan angka valid") from None
    if not result.is_finite() or result < 0:
        raise ValueError(f"Field {field} harus berupa angka finite dan tidak negatif")
    return result



def record_provider_sync(provider, status, success=False):
    with get_engine().begin() as connection:
        connection.execute(text("""INSERT INTO provider_sync(provider,last_attempt,last_success,status)
            VALUES (:provider,now(),CASE WHEN :success THEN now() ELSE NULL END,:status)
            ON CONFLICT(provider) DO UPDATE SET
                last_attempt=CASE WHEN :status='running' THEN now() ELSE provider_sync.last_attempt END,
                last_success=CASE WHEN :success THEN now() ELSE provider_sync.last_success END,
                status=:status"""), {
            "provider": provider, "status": status, "success": success,
        })

def latest_market_date(symbol, source):
    """Tanggal terakhir yang sudah tersimpan untuk satu simbol dan sumber."""
    with get_engine().connect() as connection:
        return connection.execute(text("SELECT MAX(market_date) FROM market_close WHERE symbol=:symbol AND source=:source"), {"symbol": symbol, "source": source}).scalar_one_or_none()


def incremental_start(last_date, recheck_days=3):
    """Mulai dari data terakhir, dengan overlap kalender untuk menangkap koreksi provider."""
    if last_date is None:
        return None
    return last_date - timedelta(days=recheck_days - 1)


def load_sync_checkpoint(provider, symbol):
    """Load a pending opaque cursor and the exact request range it belongs to."""
    with get_engine().connect() as connection:
        row = connection.execute(text("""
            SELECT request_start, request_end, incremental_mode, explicit_start_mode, recheck_days, next_cursor
            FROM market_sync_checkpoint
            WHERE provider=:provider AND symbol=:symbol
        """), {"provider": provider, "symbol": symbol}).mappings().first()
        return dict(row) if row else None


def checkpoint_matches(checkpoint, incremental_mode, request_start, request_end, recheck_days):
    """Resume only when the saved request options match the current CLI options."""
    if not checkpoint:
        return False
    return (
        checkpoint["incremental_mode"] == incremental_mode
        and checkpoint["request_end"] == request_end
        and checkpoint["explicit_start_mode"] == (request_start is not None)
        and (request_start is None or checkpoint["request_start"] == request_start)
        and checkpoint.get("recheck_days") == (recheck_days if incremental_mode else None)
    )


def save_sync_checkpoint(connection, provider, symbol, request_start, request_end, incremental_mode, explicit_start_mode, recheck_days, next_cursor):
    """Persist the next cursor in the same transaction as the page's OHLCV rows."""
    if not next_cursor:
        connection.execute(text("""
            DELETE FROM market_sync_checkpoint
            WHERE provider=:provider AND symbol=:symbol
        """), {"provider": provider, "symbol": symbol})
        return
    connection.execute(text("""
        INSERT INTO market_sync_checkpoint
            (provider, symbol, request_start, request_end, incremental_mode, explicit_start_mode, recheck_days, next_cursor, updated_at)
        VALUES
            (:provider, :symbol, :request_start, :request_end, :incremental_mode, :explicit_start_mode, :recheck_days, :next_cursor, now())
        ON CONFLICT (provider, symbol) DO UPDATE SET
            request_start=EXCLUDED.request_start,
            request_end=EXCLUDED.request_end,
            incremental_mode=EXCLUDED.incremental_mode,
            explicit_start_mode=EXCLUDED.explicit_start_mode,
            recheck_days=EXCLUDED.recheck_days,
            next_cursor=EXCLUDED.next_cursor,
            updated_at=now()
    """), {
        "provider": provider, "symbol": symbol, "request_start": request_start,
        "request_end": request_end, "incremental_mode": incremental_mode, "explicit_start_mode": explicit_start_mode,
        "recheck_days": recheck_days if incremental_mode else None,
        "next_cursor": next_cursor,
    })


def clear_sync_checkpoint(provider, symbol):
    with get_engine().begin() as connection:
        connection.execute(text("""
            DELETE FROM market_sync_checkpoint
            WHERE provider=:provider AND symbol=:symbol
        """), {"provider": provider, "symbol": symbol})


def main():
    parser = argparse.ArgumentParser(description="Ambil OHLCV harian dari provider yang dikonfigurasi.")
    parser.add_argument("symbols", nargs="+", help="Kode saham, contoh BBCA BBRI")
    parser.add_argument("--from", dest="start", type=date.fromisoformat, help="Tanggal awal YYYY-MM-DD; default provider 1 tahun")
    parser.add_argument("--incremental", action="store_true", help="Ambil data setelah histori tersimpan; default mengulang 3 hari terakhir untuk menangkap koreksi provider.")
    parser.add_argument("--recheck-days", type=int, default=3, help="Overlap hari kalender saat --incremental (0–30; 0 berarti hanya tanggal setelah data terakhir).")
    parser.add_argument("--to", dest="end", type=date.fromisoformat, help="Tanggal akhir YYYY-MM-DD; default hari ini WIB")
    parser.add_argument("--max-pages", type=int, default=1, help="Batas halaman Api.co.id per saham (default 1 untuk menjaga kuota; 1–20)")
    parser.add_argument("--source", choices=(SOURCE, YAHOO_SOURCE), default=YAHOO_SOURCE, help="Sumber OHLCV: api.co.id atau yahoo.finance (personal/riset)")
    parser.add_argument("--allow-unofficial-yahoo", action="store_true", help="Wajib untuk mengaktifkan Yahoo Finance; personal/riset saja, bukan persetujuan redistribusi multi-user.")
    args = parser.parse_args()
    if args.source == YAHOO_SOURCE and not args.allow_unofficial_yahoo:
        parser.error("Yahoo Finance dinonaktifkan secara default. Gunakan --allow-unofficial-yahoo hanya untuk riset/penggunaan personal setelah meninjau ketentuan sumber.")

    symbols = list(dict.fromkeys(item.strip().upper() for item in args.symbols))
    if args.source != YAHOO_SOURCE or symbols != ["^JKSE"]:
        parser.error("Sinkronisasi eksternal hanya untuk IHSG (^JKSE) dari Yahoo. Saham memakai impor BEI EOD.")
    if any(not symbol or len(symbol) > 16 or (symbol != "^JKSE" and not symbol.replace(".", "").replace("-", "").isalnum()) for symbol in symbols):
        raise SystemExit("Kode saham tidak valid.")
    if "^JKSE" in symbols and args.source != YAHOO_SOURCE:
        parser.error("Indeks ^JKSE hanya didukung oleh adapter Yahoo untuk riset personal.")
    if args.incremental and args.start:
        parser.error("Jangan gabungkan --incremental dengan --from; tanggal awal dihitung dari database.")
    if not 0 <= args.recheck_days <= 30:
        parser.error("--recheck-days harus antara 0 dan 30")
    if args.start and args.end and args.start > args.end:
        raise SystemExit("--from tidak boleh lebih besar dari --to")
    if not 1 <= args.max_pages <= 20:
        raise SystemExit("--max-pages harus antara 1 dan 20")

    total_rows = 0
    total_snapshots = 0
    for symbol in symbols:
        sync_start = args.start
        resume_cursor = None
        if args.source == SOURCE:
            try:
                checkpoint = load_sync_checkpoint(args.source, symbol)
            except Exception as exc:
                raise SystemExit(
                    f"{symbol}: checkpoint pagination belum tersedia. "
                    "Terapkan migrasi 029_market_sync_checkpoint sebelum sinkronisasi."
                ) from exc
            if checkpoint:
                same_request = checkpoint_matches(
                    checkpoint, args.incremental, args.start, args.end, args.recheck_days
                )
                if same_request:
                    sync_start = checkpoint["request_start"]
                    resume_cursor = checkpoint["next_cursor"]
                    print(f"{symbol}: melanjutkan pagination tersimpan dari cursor (rentang {sync_start or 'default'} sampai {args.end or 'default'}).")
                else:
                    clear_sync_checkpoint(args.source, symbol)
                    print(f"{symbol}: checkpoint lama dihapus karena parameter rentang sinkronisasi berubah.")
        if args.incremental and resume_cursor is None:
            sync_start = incremental_start(latest_market_date(symbol, args.source), args.recheck_days)
            if sync_start is not None and args.end is not None and sync_start > args.end:
                print(f"{symbol}: dilewati; histori sudah mencakup sampai {args.end} (tanpa request provider).")
                continue
        record_provider_sync(args.source, "running")
        try:
            with suppress_untrusted_provider_logs():
                if args.source == SOURCE:
                    bars, pages, next_cursor, source_as_of = fetch_api_daily(
                        symbol, sync_start, args.end, args.max_pages, cursor=resume_cursor
                    )
                else:
                    bars = fetch_yahoo_daily(symbol, sync_start, args.end)
                    pages, next_cursor, source_as_of = 1, None, None
        except (ApiCoIdError, YahooFinanceError, ValueError, OSError) as exc:
            record_provider_sync(args.source, "failed")
            raise SystemExit(f"{symbol}: sinkronisasi dihentikan ({type(exc).__name__}): {provider_diagnostic(exc)}") from None
        if not bars:
            if args.source == SOURCE:
                with get_engine().begin() as connection:
                    save_sync_checkpoint(
                        connection, args.source, symbol, sync_start, args.end,
                        args.incremental, args.start is not None, args.recheck_days if args.incremental else None, next_cursor,
                    )
            record_provider_sync(args.source, "ok", success=True)
            print(f"{symbol}: provider tidak mengembalikan bar pada rentang tersebut ({pages} request).")
            if next_cursor:
                print(f"{symbol}: cursor lanjutan tersimpan; jalankan ulang perintah yang sama untuk melanjutkan.")
            continue

        try:
            provider_timestamp = datetime.fromisoformat(source_as_of.replace("Z", "+00:00")) if source_as_of else None
        except (AttributeError, ValueError):
            record_provider_sync(args.source, "failed")
            raise SystemExit(f"{symbol}: metadata as_of provider tidak valid.") from None
        if provider_timestamp is not None and provider_timestamp.utcoffset() is None:
            record_provider_sync(args.source, "failed")
            raise SystemExit(f"{symbol}: metadata as_of provider tidak memiliki zona waktu.")
        prepared = []
        for bar in bars:
            try:
                market_date = date.fromisoformat(str(bar["date"])[:10])
                opening = decimal_value(bar["open"], "open")
                high = decimal_value(bar["high"], "high")
                low = decimal_value(bar["low"], "low")
                close = decimal_value(bar["close"], "close")
                volume = decimal_value(bar["volume"], "volume")
                if min(opening, high, low, close) <= 0 or high < max(opening, close) or low > min(opening, close):
                    raise ValueError("Rentang OHLC tidak konsisten")
                if high < low:
                    raise ValueError("high lebih kecil dari low")
                prepared.append({
                    "symbol": symbol, "market_date": market_date, "open_price": opening,
                    "high_price": high, "low_price": low, "close_price": close,
                    "volume": volume, "source": args.source,
                    "source_timestamp": provider_timestamp or datetime.combine(market_date, time.min, tzinfo=WIB),
                })
            except (KeyError, ValueError, InvalidOperation) as exc:
                record_provider_sync(args.source, "failed")
                raise SystemExit(f"{symbol}: bar provider tidak valid: {exc}") from None

        try:
            with get_engine().begin() as connection:
                for row in prepared:
                    connection.execute(text("""INSERT INTO market_close
                        (symbol,market_date,open_price,high_price,low_price,close_price,volume,source,source_timestamp,data_status)
                        VALUES (:symbol,:market_date,:open_price,:high_price,:low_price,:close_price,:volume,:source,:source_timestamp,'historical')
                        ON CONFLICT (symbol,market_date,source) DO UPDATE SET
                        open_price=EXCLUDED.open_price, high_price=EXCLUDED.high_price,
                        low_price=EXCLUDED.low_price, close_price=EXCLUDED.close_price,
                        volume=EXCLUDED.volume, source_timestamp=EXCLUDED.source_timestamp,
                        data_status='historical'"""), row)
                # Indeks bukan emiten dan tidak boleh masuk ke snapshot screener saham.
                refreshed = False if symbol == "^JKSE" else refresh_indicator_snapshot(connection, symbol, args.source)
                if args.source == SOURCE:
                    save_sync_checkpoint(
                        connection, args.source, symbol, sync_start, args.end,
                        args.incremental, args.start is not None, args.recheck_days if args.incremental else None, next_cursor,
                    )
        except Exception:
            record_provider_sync(args.source, "failed")
            raise
        record_provider_sync(args.source, "ok", success=True)
        total_rows += len(prepared)
        total_snapshots += int(bool(refreshed))
        snapshot_status = 'tidak dibuat untuk indeks' if symbol == '^JKSE' else 'diperbarui' if refreshed else 'belum cukup data'
        print(f"{symbol}: {len(prepared)} bar OHLCV tersimpan; {pages} request; snapshot {snapshot_status}.")
        if next_cursor:
            print(f"{symbol}: masih ada halaman lanjutan; cursor tersimpan. Jalankan ulang perintah yang sama untuk melanjutkan (setiap halaman memakai hit tambahan).")

    mode = f"incremental (recheck {args.recheck_days} hari)" if args.incremental else "rentang penuh/terpilih"
    print(f"Selesai: {total_rows} bar tersimpan/diperbarui; {total_snapshots} snapshot indikator diperbarui; sumber={args.source}; mode={mode}.")
    if args.source == SOURCE:
        try:
            usage = get_api_co_id_usage()
            print(f"Kuota Api.co.id {usage['usage_month']}: {usage['used']}/{usage['limit']} hit; tersisa {usage['remaining']}. (Meter lokal, bukan angka pemakaian resmi provider.)")
        except ApiCoIdQuotaExceeded as exc:
            print(f"Status kuota belum dapat dibaca ({type(exc).__name__}): {provider_diagnostic(exc)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(f"Sinkronisasi gagal ({type(exc).__name__}); detail disembunyikan.") from None
