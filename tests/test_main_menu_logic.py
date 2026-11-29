"""Pure and mocked BEI screener regression tests; no database connection."""
from decimal import Decimal

import pytest
from pydantic import ValidationError
from app.modules.market import bei_screener


def test_bei_screener_validates_reversed_price_range_and_negative_pagination():
    with pytest.raises(ValidationError):
        bei_screener.BeiScreenerInput(min_price="200", max_price="100")
    with pytest.raises(ValidationError):
        bei_screener.BeiScreenerInput(offset=-1)


@pytest.mark.parametrize("count,has_more", [(0, False), (50, False), (51, True)])
def test_bei_screener_serializes_decimals_and_uses_extra_row_for_pagination(monkeypatch, count, has_more):
    calls = []
    def rows(params):
        calls.append(params)
        return [{"symbol": f"S{i}", "close_price": Decimal("1234.50"), "return_20_pct": None}
                for i in range(count)]
    monkeypatch.setattr(bei_screener, "screen_rows", rows)
    result = bei_screener.screen(bei_screener.BeiScreenerInput(offset=50, rising_20=True))
    assert result["meta"]["has_more"] is has_more
    assert result["meta"]["offset"] == 50
    assert calls[0]["offset"] == 50
    assert len(result["data"]) == min(count, 50)
    if count:
        assert result["data"][0]["close_price"] == "1234.50"
        assert result["data"][0]["return_20_pct"] is None
        assert result["data"][0]["reasons"]
