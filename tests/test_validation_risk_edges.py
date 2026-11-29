"""Boundary checks for existing historical trading calculations."""
from decimal import Decimal
from datetime import date, datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.modules.market.risk_management import calculate_trading_plan
from app.modules.risk.schema import PositionSizeInput
from app.modules.risk.service import calculate


def test_atr_trailing_activation_and_monotonic_peak():
    candles = [{"high_price": 105, "low_price": 95, "close_price": 100} for _ in range(15)]
    levels = [calculate_trading_plan(candles, 100, peak)["trailing_stop"]["current"]
              for peak in (100, 119, 120, 121, 125)]
    assert levels == [Decimal("80.00"), Decimal("80.00"), Decimal("100.00"),
                      Decimal("101.00"), Decimal("105.00")]
    assert calculate_trading_plan(candles[:14], 100) is None


def test_position_sizing_respects_fee_liquidity_and_zero_cash():
    values = dict(equity="1000000", cash="1000000", entry="1000", stop="900",
                  risk_fraction="0.10", max_allocation_fraction="1", buy_fee_fraction="0.01",
                  sell_fee_fraction="0.01", slippage_fraction="0", lot_size=100,
                  max_liquid_shares=250)
    result = calculate(PositionSizeInput(**values))
    assert result["shares"] == 200
    assert result["estimated_loss_at_stop"] == "23800.00"
    assert "liquidity" in result["limiting_factors"]
    assert calculate(PositionSizeInput(**{**values, "cash": "0"}))["shares"] == 0
    with pytest.raises(ValidationError):
        PositionSizeInput(**{**values, "stop": values["entry"]})


@pytest.mark.parametrize("snapshot,expected", [
    ({"close_price": 120, "sma_20": 110, "sma_50": 100, "rsi_14": 70,
      "macd_histogram": 1, "volume_ratio_20": 1.2}, "BUY"),
    ({"close_price": 120, "sma_20": 110, "sma_50": 100, "rsi_14": 71,
      "macd_histogram": 1, "volume_ratio_20": 1.2}, "HOLD"),
    ({"close_price": 80, "sma_20": 90, "sma_50": 100, "rsi_14": 34,
      "macd_histogram": 0, "volume_ratio_20": 0}, "SELL"),
    ({"close_price": 90, "sma_20": 90, "sma_50": 100, "rsi_14": 34,
      "macd_histogram": 0, "volume_ratio_20": 0}, "HOLD"),
    ({"close_price": 90, "sma_20": 90, "sma_50": 100, "rsi_14": None,
      "macd_histogram": 0, "volume_ratio_20": 0}, "NO SIGNAL"),
])
def test_signal_boundaries_and_missing_values(monkeypatch, snapshot, expected):
    from app.modules.market import intelligence, repository, service

    today = datetime.now(intelligence.WIB).date()
    rows = [{"market_date": today - timedelta(days=i), "close_price": Decimal("100"),
             "source_timestamp": datetime.now(timezone.utc)} for i in range(50)]
    monkeypatch.setattr(repository, "recent_closes", lambda *args, **kwargs: rows)
    monkeypatch.setattr(repository, "recent_bei_eod_closes", lambda *args, **kwargs: [])
    monkeypatch.setattr(repository, "available_sources", lambda *args: [])
    monkeypatch.setattr(service, "calculate_indicator_snapshot", lambda rows: snapshot)
    monkeypatch.setattr(service, "fundamental_score", lambda *args: {"scores": []})
    assert intelligence.evaluate_symbol("BBCA", "test", today)["signal"] == expected


def test_indicator_warmup_order_and_zero_volume():
    from app.modules.market.service import calculate_indicator_snapshot

    start = date(2025, 1, 1)
    rows = [{"symbol": "TEST", "source": "test", "market_date": start + timedelta(days=i),
             "close_price": Decimal(i + 1), "high_price": Decimal(i + 2),
             "volume": Decimal(0), "source_timestamp": None, "fetched_at": None}
            for i in range(34)][::-1]
    short = calculate_indicator_snapshot(rows[:14])
    assert short["rsi_14"] is None and short["sma_20"] is None
    full = calculate_indicator_snapshot(rows)
    assert full["sma_5"] == Decimal("32.000000")
    assert full["sma_20"] == Decimal("24.500000")
    assert full["sma_50"] is None and full["rsi_14"] == Decimal("100.000000")
    assert full["previous_20_high"] == Decimal("34.000000")
    assert full["volume_ratio_20"] is None
    assert full["macd_signal"] is not None


def test_atr_gap_and_no_volatility():
    from app.modules.market.risk_management import calculate_atr

    flat = [{"high_price": 100, "low_price": 100, "close_price": 100} for _ in range(15)]
    assert calculate_atr(flat) == 0
    assert calculate_trading_plan(flat, 100) is None
    gap = [dict(row) for row in flat]
    gap[0] = {"high_price": 120, "low_price": 110, "close_price": 115}
    assert calculate_atr(gap) == Decimal(20) / 14


@pytest.mark.parametrize("override,limiter", [
    ({"cash": "99999"}, "cash"),
    ({"max_allocation_fraction": "0.05"}, "allocation"),
    ({"risk_fraction": "0.001"}, "risk"),
    ({"max_liquid_shares": 99}, "liquidity"),
])
def test_position_sizing_zero_lots_when_each_limit_too_small(override, limiter):
    values = dict(equity="1000000", cash="1000000", entry="1000", stop="900",
                  risk_fraction="0.1", max_allocation_fraction="1", buy_fee_fraction="0",
                  sell_fee_fraction="0", slippage_fraction="0", lot_size=100,
                  max_liquid_shares=10000)
    result = calculate(PositionSizeInput(**{**values, **override}))
    assert result["lots"] == 0 and limiter in result["limiting_factors"]


@pytest.mark.parametrize("score,close,macd,expected", [
    ("70", "101", "1", "BUY"), ("69.99", "101", "1", "HOLD"),
    ("30", "99", "0", "SELL"), ("30.01", "99", "0", "HOLD"),
    ("70", "100", "1", "HOLD"), ("30", "99", "0.01", "HOLD"),
])
def test_signal_exact_score_boundaries(monkeypatch, score, close, macd, expected):
    from app.modules.market import intelligence, repository, service

    today = datetime.now(intelligence.WIB).date()
    rows = [{"market_date": today - timedelta(days=i), "close_price": Decimal("100"),
             "source_timestamp": datetime.now(timezone.utc)} for i in range(50)]
    snapshot = {"close_price": close, "sma_20": "100", "sma_50": "90",
                "rsi_14": "60", "macd_histogram": macd, "volume_ratio_20": "1"}
    monkeypatch.setattr(repository, "recent_closes", lambda *args, **kwargs: rows)
    monkeypatch.setattr(repository, "recent_bei_eod_closes", lambda *args, **kwargs: [])
    monkeypatch.setattr(repository, "available_sources", lambda *args: [])
    monkeypatch.setattr(service, "calculate_indicator_snapshot", lambda rows: snapshot)
    monkeypatch.setattr(service, "fundamental_score", lambda *args: {"scores": []})
    monkeypatch.setattr(intelligence, "blend_news_score", lambda *args: (Decimal(score), None))
    assert intelligence.evaluate_symbol("BBCA", "test", today)["signal"] == expected


def test_backtest_indicator_warmup_and_flat_series():
    from app.modules.backtest.engine import _ema, _rsi, before_day

    flat = [Decimal("100")] * 15
    assert _ema(flat[:8], 9) is None
    assert _ema(flat[:9], 9) == Decimal("100")
    assert _rsi(flat[:14]) is None
    assert _rsi(flat) == Decimal("50")
    assert before_day(date(2026, 11, 26)).isoformat() == "2026-11-25T17:00:00+00:00"
