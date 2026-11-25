"""Otorisasi untuk pembacaan data pasar."""
from fastapi import HTTPException
from app.modules.auth import service as auth_service
from app.modules.auth import repository as auth_repository

def authorize(token):
    user = auth_service.current_user(token)
    if not user: raise HTTPException(401, "Silakan login")
    _, permissions = auth_repository.account_permissions(user['id'])
    if 'market.view' not in permissions: raise HTTPException(403, "Tidak memiliki izin melihat data pasar")
    return user['id']


def technical_indicators(symbol, source):
    """Indikator memakai data terbaru satu sumber; tidak untuk backtest point-in-time."""
    from . import repository
    rows = repository.recent_closes(symbol, source)
    return calculate_indicators(symbol, source, rows)

def calculate_indicators(symbol, source, rows):
    from decimal import Decimal, ROUND_HALF_UP, localcontext
    if not rows: return None
    prices = [row['close_price'] for row in reversed(rows)]  # Lama ke baru, tanpa mencampur provider.
    with localcontext() as context:
        context.prec = 50
        def rounded(value):
            return str(value.quantize(Decimal('0.000001'), rounding=ROUND_HALF_UP)) if value is not None else None
        def sma(values, window):
            return sum(values[-window:], Decimal('0')) / window if len(values) >= window else None
        def ema_series(values, window):
            # EMA dimulai dari SMA window pertama, lalu diperbarui secara berurutan.
            if len(values) < window: return []
            value = sum(values[:window], Decimal('0')) / window
            result = [value]
            factor = Decimal(2) / (window + 1)
            for price in values[window:]:
                value += factor * (price - value)
                result.append(value)
            return result
        averages = {f'sma_{window}': rounded(sma(prices, window)) for window in (5, 20, 50, 200)}
        emas = {}
        for window in (9, 21, 50):
            sequence = ema_series(prices, window)
            emas[f'ema_{window}'] = rounded(sequence[-1]) if sequence else None
        rsi = None
        if len(prices) >= 15:
            changes = [prices[index] - prices[index - 1] for index in range(1, len(prices))]
            gain = sum((max(change, Decimal('0')) for change in changes[:14]), Decimal('0')) / 14
            loss = sum((max(-change, Decimal('0')) for change in changes[:14]), Decimal('0')) / 14
            for change in changes[14:]:
                gain = (gain * 13 + max(change, Decimal('0'))) / 14
                loss = (loss * 13 + max(-change, Decimal('0'))) / 14
            rsi = Decimal(50) if gain == 0 and loss == 0 else Decimal(100) if loss == 0 else Decimal(100) - Decimal(100) / (1 + gain / loss)
        # Kedua EMA disejajarkan mulai dari observasi ke-26.
        fast, slow = ema_series(prices, 12), ema_series(prices, 26)
        macd_values = [fast[index + 14] - value for index, value in enumerate(slow)] if slow else []
        signal_values = ema_series(macd_values, 9)
        macd = macd_values[-1] if macd_values else None
        signal = signal_values[-1] if signal_values else None
        return {'symbol': symbol, 'source': source, 'data_status': 'historical', 'latest_date': rows[0]['market_date'], 'latest_source_timestamp': rows[0]['source_timestamp'], 'latest_fetched_at': rows[0]['fetched_at'], 'observations': len(rows), 'averages': averages, 'ema': emas, 'rsi_14': rounded(rsi), 'macd': {'line': rounded(macd), 'signal': rounded(signal), 'histogram': rounded(macd - signal) if signal is not None else None}, 'calculation': 'Indikator penutupan historis dari satu sumber; bukan sinyal atau rekomendasi.'}
