"""Adapter Yahoo Finance untuk OHLCV harian historis (penggunaan personal/riset)."""
from datetime import date, timedelta


class YahooFinanceError(RuntimeError):
    """Kesalahan saat mengambil data historis dari Yahoo Finance."""


def fetch_daily(symbol: str, start: date | None = None, end: date | None = None):
    if symbol.strip().upper() != "^JKSE":
        raise YahooFinanceError("Yahoo hanya digunakan untuk IHSG (^JKSE). Saham memakai impor BEI EOD.")
    try:
        import yfinance as yf
    except ImportError:
        raise YahooFinanceError(
            "Dependensi yfinance belum terpasang. Jalankan pip install -r requirements.txt."
        ) from None

    # ^JKSE adalah indeks, bukan emiten; jangan menambahkan akhiran saham.
    # Identitas indeks lain belum diverifikasi dan tidak dipetakan di sini.
    ticker = symbol if symbol.upper() == "^JKSE" or symbol.upper().endswith(".JK") else f"{symbol}.JK"
    params = {
        "interval": "1d",
        "auto_adjust": False,
        "actions": False,
        "progress": False,
        "threads": False,
        "timeout": 20,
        "multi_level_index": False,
    }
    if start is None and end is None:
        params["period"] = "1y"
    else:
        if start is None:
            start = end - timedelta(days=365)
        params["start"] = start.isoformat()
        if end is not None:
            # Yahoo memakai end eksklusif; CLI menerima tanggal akhir inklusif.
            params["end"] = (end + timedelta(days=1)).isoformat()

    try:
        frame = yf.download(ticker, **params)
    except Exception as exc:
        raise YahooFinanceError(
            f"Yahoo Finance gagal mengambil {ticker} ({type(exc).__name__})."
        ) from None
    if frame is None or frame.empty:
        raise YahooFinanceError(
            f"Tidak ada data OHLCV Yahoo Finance untuk {ticker} pada rentang tersebut."
        )

    # yfinance kadang mengembalikan MultiIndex walau hanya satu ticker.
    if getattr(frame.columns, "nlevels", 1) > 1:
        frame.columns = frame.columns.get_level_values(0)

    rows = []
    for timestamp, bar in frame.iterrows():
        rows.append({
            "date": timestamp.date().isoformat(),
            "open": bar.get("Open"),
            "high": bar.get("High"),
            "low": bar.get("Low"),
            "close": bar.get("Close"),
            "volume": bar.get("Volume"),
        })
    return rows
