"""Isolated symbol mapping checks: no provider or database requests."""
import sys
from datetime import datetime
from types import SimpleNamespace

import pytest

from app.modules.market.providers.yahoo_finance import fetch_daily


@pytest.mark.parametrize(("symbol", "expected"), [
    ("BBCA", "BBCA.JK"),
    ("BBRI.JK", "BBRI.JK"),
    ("^JKSE", "^JKSE"),
])
def test_fetch_daily_maps_verified_symbols(monkeypatch, symbol, expected):
    calls = []

    class Frame:
        empty = False
        columns = SimpleNamespace(nlevels=1)

        def iterrows(self):
            yield datetime(2026, 11, 26), {"Open": 1, "High": 2, "Low": 1, "Close": 2, "Volume": 0}

    def download(ticker, **kwargs):
        calls.append((ticker, kwargs))
        return Frame()

    monkeypatch.setitem(sys.modules, "yfinance", SimpleNamespace(download=download))
    result = fetch_daily(symbol)

    assert calls[0][0] == expected
    assert calls[0][1]["auto_adjust"] is False
    assert result[0]["date"] == "2026-11-26"
