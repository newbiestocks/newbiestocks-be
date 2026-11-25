"""Otorisasi dan perhitungan indikator historis."""
from decimal import Decimal, ROUND_HALF_UP, localcontext
from fastapi import HTTPException
from app.modules.auth import service as auth_service
from app.modules.auth import repository as auth_repository


def authorize(token):
    user = auth_service.current_user(token)
    if not user:
        raise HTTPException(401, "Silakan login")
    _, permissions = auth_repository.account_permissions(user["id"])
    if "market.view" not in permissions:
        raise HTTPException(403, "Tidak memiliki izin melihat data pasar")
    return user["id"]


def calculate_indicator_snapshot(rows):
    """Hitung snapshot terbaru dari rows terbaru-ke-terlama, tanpa mencampur sumber."""
    if not rows:
        return None
    with localcontext() as context:
        context.prec = 50

        def dec(value):
            return None if value is None else Decimal(value)

        def rounded(value):
            return value.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP) if value is not None else None

        def sma(values, window):
            return sum(values[-window:], Decimal("0")) / window if len(values) >= window else None

        def ema_series(values, window):
            if len(values) < window:
                return []
            value = sum(values[:window], Decimal("0")) / window
            result = [value]
            factor = Decimal(2) / Decimal(window + 1)
            for price in values[window:]:
                value += factor * (price - value)
                result.append(value)
            return result

        ordered = list(reversed(rows))
        prices = [dec(row["close_price"]) for row in ordered]
        latest = rows[0]
        averages = {f"sma_{window}": rounded(sma(prices, window)) for window in (5, 20, 50, 200)}
        emas = {}
        for window in (9, 21, 50):
            values = ema_series(prices, window)
            emas[f"ema_{window}"] = rounded(values[-1]) if values else None

        rsi = None
        if len(prices) >= 15:
            changes = [prices[i] - prices[i - 1] for i in range(1, len(prices))]
            gain = sum((max(change, Decimal("0")) for change in changes[:14]), Decimal("0")) / 14
            loss = sum((max(-change, Decimal("0")) for change in changes[:14]), Decimal("0")) / 14
            for change in changes[14:]:
                gain = (gain * 13 + max(change, Decimal("0"))) / 14
                loss = (loss * 13 + max(-change, Decimal("0"))) / 14
            rsi = Decimal(50) if gain == 0 and loss == 0 else Decimal(100) if loss == 0 else Decimal(100) - Decimal(100) / (1 + gain / loss)

        fast, slow = ema_series(prices, 12), ema_series(prices, 26)
        macd_values = [fast[index + 14] - value for index, value in enumerate(slow)] if slow else []
        signal_values = ema_series(macd_values, 9)
        macd_line = macd_values[-1] if macd_values else None
        macd_signal = signal_values[-1] if signal_values else None

        previous = rows[1:21]
        prior_highs = [dec(row.get("high_price")) for row in previous]
        previous_20_high = max(prior_highs) if len(previous) == 20 and all(v is not None for v in prior_highs) else None
        prior_volumes = [dec(row.get("volume")) for row in previous]
        average_volume_20 = sum(prior_volumes, Decimal("0")) / 20 if len(previous) == 20 and all(v is not None for v in prior_volumes) else None
        latest_volume = dec(latest.get("volume"))
        volume_ratio = latest_volume / average_volume_20 if latest_volume is not None and average_volume_20 not in (None, Decimal("0")) else None

        return {
            "symbol": latest["symbol"], "source": latest["source"], "market_date": latest["market_date"],
            "close_price": rounded(dec(latest["close_price"])), "source_timestamp": latest["source_timestamp"],
            "fetched_at": latest["fetched_at"], "observations": len(rows),
            **{key: value for key, value in averages.items()},
            **{key: value for key, value in emas.items()},
            "rsi_14": rounded(rsi), "macd_line": rounded(macd_line),
            "macd_signal": rounded(macd_signal),
            "macd_histogram": rounded(macd_line - macd_signal) if macd_line is not None and macd_signal is not None else None,
            "previous_20_high": rounded(previous_20_high),
            "average_volume_20": rounded(average_volume_20),
            "latest_volume": rounded(latest_volume), "volume_ratio_20": rounded(volume_ratio),
        }


def technical_indicators(symbol, source):
    from . import repository
    rows = [dict(row) for row in repository.recent_closes(symbol, source)]
    if rows:
        rows[0].setdefault("symbol", symbol)
        rows[0].setdefault("source", source)
    snapshot = calculate_indicator_snapshot(rows)
    if snapshot is None:
        return None
    return {
        "symbol": symbol, "source": source, "data_status": "historical",
        "latest_date": snapshot["market_date"], "latest_source_timestamp": snapshot["source_timestamp"],
        "latest_fetched_at": snapshot["fetched_at"], "observations": snapshot["observations"],
        "averages": {f"sma_{w}": str(snapshot[f"sma_{w}"]) if snapshot[f"sma_{w}"] is not None else None for w in (5, 20, 50, 200)},
        "ema": {f"ema_{w}": str(snapshot[f"ema_{w}"]) if snapshot[f"ema_{w}"] is not None else None for w in (9, 21, 50)},
        "rsi_14": str(snapshot["rsi_14"]) if snapshot["rsi_14"] is not None else None,
        "macd": {
            "line": str(snapshot["macd_line"]) if snapshot["macd_line"] is not None else None,
            "signal": str(snapshot["macd_signal"]) if snapshot["macd_signal"] is not None else None,
            "histogram": str(snapshot["macd_histogram"]) if snapshot["macd_histogram"] is not None else None,
        },
        "calculation": "Indikator penutupan historis dari satu sumber; bukan sinyal atau rekomendasi.",
    }


def fundamental_score(symbol, source, as_of):
    """Hitung skor terpisah per sumber dari observasi point-in-time."""
    from . import repository
    from .fundamental_scoring import calculate_fundamental_score

    summary = repository.fundamental_summary(symbol, source, as_of)
    grouped = {}
    for item in summary["metrics"]:
        grouped.setdefault(item["source"], {}).setdefault(item["fiscal_period"], {})[item["metric"]] = item
    scores = []
    for item_source, periods in sorted(grouped.items()):
        # Jangan campur rasio dari periode laporan yang berbeda.
        latest_period = max(periods)
        scores.append(
            calculate_fundamental_score(
                symbol, item_source, latest_period, periods[latest_period], as_of
            )
        )
    return {
        "symbol": symbol,
        "as_of": as_of,
        "scores": scores,
        "source_count": len(scores),
        "data_status": "reported_fundamental",
    }
