from decimal import Decimal

import pytest

from app.modules.market.tick import ceil_tick, floor_tick, tick_size


@pytest.mark.parametrize('previous,tick', [
    ('199.99', 1), ('200', 2), ('499.99', 2), ('500', 5),
    ('1999.99', 5), ('2000', 10), ('4999.99', 10), ('5000', 25),
])
def test_tick_based_on_previous_close(previous, tick):
    assert tick_size(previous) == tick
    assert floor_tick('2001', previous) == (Decimal(2001) // tick) * tick
    assert ceil_tick('2001', previous) >= 2001
    assert ceil_tick('2001', previous) % tick == 0


def test_tick_rejects_invalid_or_zero_result():
    with pytest.raises(ValueError):
        tick_size(0)
    with pytest.raises(ValueError):
        floor_tick('0.5', 100)


def test_atr_plan_prices_use_previous_close_tick():
    from app.modules.market.risk_management import calculate_trading_plan

    candles = [{'high_price': Decimal('5020'), 'low_price': Decimal('4980'),
                'close_price': Decimal('5000')} for _ in range(15)]
    plan = calculate_trading_plan(candles, Decimal('5011'), Decimal('5300'))
    assert plan['tick_size'] == 25
    assert plan['stop_loss'] % 25 == 0
    assert plan['trailing_stop']['current'] % 25 == 0
    assert plan['trailing_stop']['activation_price'] % 25 == 0
    assert all(target % 25 == 0 for target in plan['take_profit'].values())
