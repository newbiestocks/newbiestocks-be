from datetime import date, datetime, timezone

from fastapi.testclient import TestClient

from app.main import app
from app.modules.market import bei_eod_route


def test_bei_eod_endpoint_returns_historical_summary(monkeypatch):
    monkeypatch.setattr(bei_eod_route.service, "authorize", lambda token: 7)
    monkeypatch.setattr(
        bei_eod_route,
        "list_summaries",
        lambda *args: [{
            "symbol": "BBCA",
            "market_date": date(2026, 11, 25),
            "close_price": "5100",
            "high_price": "5200",
            "low_price": "5000",
            "change_value": "-100",
            "volume": "123456",
            "transaction_value": "628000000",
            "frequency": 1234,
            "source": "bei.public.eod",
            "source_url": "https://www.idx.co.id/id/data-pasar/ringkasan-perdagangan/ringkasan-saham",
            "fetched_at": datetime(2026, 11, 26, tzinfo=timezone.utc),
        }],
    )
    response = TestClient(app).get(
        "/api/v1/market/bei-eod?symbol=bbca",
        cookies={"newbiestock_session": "test-session"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["data"][0]["symbol"] == "BBCA"
    assert payload["data"][0]["close_price"] == "5100"
    assert payload["meta"]["market_data_type"] == "eod_summary"
    assert payload["meta"]["data_status"] == "historical"


def test_bei_eod_endpoint_rejects_invalid_symbol(monkeypatch):
    monkeypatch.setattr(bei_eod_route.service, "authorize", lambda token: 7)
    response = TestClient(app).get(
        "/api/v1/market/bei-eod?symbol=invalid%20symbol",
        cookies={"newbiestock_session": "test-session"},
    )
    assert response.status_code == 422
