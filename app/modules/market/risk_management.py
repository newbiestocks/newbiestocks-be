"""Perhitungan rencana risiko berbasis ATR; bukan rekomendasi atau eksekusi order."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
from .tick import ceil_tick, floor_tick, tick_size


def _decimal(value, label):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{label} harus berupa angka valid.") from exc
    if not result.is_finite():
        raise ValueError(f"{label} harus berupa angka finite.")
    return result


def calculate_atr(rows, period=14):
    """ATR sederhana 14 periode dari candle tersimpan terbaru-ke-terlama."""
    if not isinstance(period, int) or period < 1:
        raise ValueError("Periode ATR harus berupa bilangan bulat positif.")
    if len(rows or []) < period + 1:
        return None
    ordered = list(reversed(rows[:period + 1]))
    true_ranges = []
    validated = []
    for candle in ordered:
        high = _decimal(candle.get("high_price"), "High")
        low = _decimal(candle.get("low_price"), "Low")
        close = _decimal(candle.get("close_price"), "Close")
        if min(high, low, close) <= 0 or high < low or high < close or low > close:
            raise ValueError("Data OHLC tidak valid untuk perhitungan ATR.")
        validated.append((high, low, close))
    previous_close = validated[0][2]
    for high, low, close in validated[1:]:
        true_ranges.append(max(high - low, abs(high - previous_close), abs(low - previous_close)))
        previous_close = close
    return sum(true_ranges, Decimal("0")) / Decimal(period)


def calculate_trading_plan(rows, entry_price, peak_price=None):
    """Return entry, ATR stop, R-multiple targets and a transparent trailing rule."""
    with localcontext() as context:
        context.prec = 40
        entry = _decimal(entry_price, "Entry price")
        if entry <= 0:
            raise ValueError("Entry price harus lebih besar dari nol.")
        atr = calculate_atr(rows, 14)
        if atr is None or atr <= 0:
            return None
        peak = _decimal(peak_price, "Peak price") if peak_price is not None else entry
        if peak < entry:
            raise ValueError("Peak price tidak boleh lebih rendah dari entry price.")
        # A minimum 3% buffer avoids an unrealistically tight stop when ATR is tiny.
        risk_per_share = max(atr * Decimal("2"), entry * Decimal("0.03"))
        previous = _decimal(rows[0].get("close_price"), "Previous close")
        stop = entry - risk_per_share
        if stop <= 0:
            raise ValueError("Risiko ATR terlalu besar dibanding entry; rencana tidak dapat dihitung.")
        stop = floor_tick(stop, previous)
        risk_per_share = entry - stop
        trailing_distance = atr * Decimal("2")
        activation_price = ceil_tick(entry + risk_per_share, previous)
        # Trailing only becomes active after price reaches the activation level.
        trailing_stop = max(stop, floor_tick(peak - trailing_distance, previous)) if peak >= activation_price else stop
        quant = lambda value: value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return {
            "entry_price": quant(entry),
            "atr_14": quant(atr),
            "risk_per_share": quant(risk_per_share),
            "risk_percent": quant(risk_per_share / entry * Decimal("100")),
            "stop_loss": quant(stop),
            "take_profit": {
                "tp_1": floor_tick(entry + risk_per_share * Decimal("1.5"), previous),
                "tp_2": floor_tick(entry + risk_per_share * Decimal("2"), previous),
                "tp_3": floor_tick(entry + risk_per_share * Decimal("3"), previous),
            },
            "trailing_stop": {
                "initial": quant(stop),
                "activation_price": activation_price,
                "distance": quant(trailing_distance),
                "current": quant(trailing_stop),
                "reference_peak": quant(peak),
                "formula": "stop_loss until activation; then max(stop_loss, peak_price - 2 x ATR14)",
            },
            "method": "atr14_two_times_with_three_percent_minimum_v2_tick",
            "tick_size": tick_size(previous),
            "market_date": rows[0].get("market_date") if rows else None,
            "disclaimer": "Simulasi berbasis histori OHLC. Fraksi memakai close historis terakhir sebagai perkiraan previous; verifikasi previous sesi aktual. Belum memperhitungkan gap, biaya, slippage, likuiditas, corporate action, atau auto-reject. Bukan perintah transaksi.",
        }
