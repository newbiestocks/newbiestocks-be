"""IDX equity tick size fixed by the previous close for the trading day."""
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR


def tick_size(previous):
    price = Decimal(str(previous))
    if not price.is_finite() or price <= 0:
        raise ValueError("Harga previous harus positif dan finite")
    if price < 200:
        return Decimal(1)
    if price < 500:
        return Decimal(2)
    if price < 2000:
        return Decimal(5)
    if price < 5000:
        return Decimal(10)
    return Decimal(25)


def floor_tick(value, previous):
    price = Decimal(str(value))
    if not price.is_finite() or price <= 0:
        raise ValueError("Harga harus positif dan finite")
    tick = tick_size(previous)
    result = (price / tick).to_integral_value(rounding=ROUND_FLOOR) * tick
    if result <= 0:
        raise ValueError("Harga di bawah fraksi yang tersedia")
    return result


def ceil_tick(value, previous):
    price = Decimal(str(value))
    if not price.is_finite() or price <= 0:
        raise ValueError("Harga harus positif dan finite")
    tick = tick_size(previous)
    return (price / tick).to_integral_value(rounding=ROUND_CEILING) * tick
