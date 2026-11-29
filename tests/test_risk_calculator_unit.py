"""Risk calculator tests using Decimal and mocked auth; never connect to a database."""
from decimal import Decimal
import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient
from app.modules.risk.schema import PositionSizeInput
from app.modules.risk import service

BASE = dict(equity="1000000", cash="500000", entry="1000", stop="900", risk_fraction="0.01",
            max_allocation_fraction="0.20", buy_fee_fraction="0", sell_fee_fraction="0",
            slippage_fraction="0", lot_size=100, max_liquid_shares=1000)


def test_known_risk_budget_and_lot_rounding():
    result = service.calculate(PositionSizeInput(**BASE))
    assert result["lots"] == 1 and result["shares"] == 100
    assert result["estimated_entry_cost"] == "100000.00"
    assert result["estimated_loss_at_stop"] == "10000.00"
    assert result["risk_budget"] == "10000.00"
    assert result["limiting_factors"] == ["risk"]


@pytest.mark.parametrize("changes,limiter", [
    ({"cash": "99999"}, "cash"),
    ({"risk_fraction": "0.009999"}, "risk"),
    ({"max_allocation_fraction": "0.099999"}, "allocation"),
    ({"max_liquid_shares": 99}, "liquidity"),
    ({"cash": "0"}, "cash"),
    ({"max_liquid_shares": 0}, "liquidity"),
])
def test_each_limit_can_prevent_one_lot(changes, limiter):
    result = service.calculate(PositionSizeInput(**{**BASE, **changes}))
    assert result["lots"] == 0 and result["shares"] == 0
    assert limiter in result["limiting_factors"]


def test_fee_and_slippage_are_included_in_cash_and_stop_loss():
    p = PositionSizeInput(**{**BASE, "risk_fraction": "0.10", "max_allocation_fraction": "1",
                            "buy_fee_fraction": "0.0015", "sell_fee_fraction": "0.0025", "slippage_fraction": "0.001"})
    result = service.calculate(p)
    assert result["lots"] == 4
    assert result["estimated_entry_cost"] == "401000.60"
    assert result["estimated_loss_at_stop"] == "42259.70"
    assert result["limiting_factors"] == ["cash"]


@pytest.mark.parametrize("changes", [
    {"stop": "1000"}, {"stop": "1001"}, {"equity": "0"}, {"entry": "-1"},
    {"cash": "-1"}, {"risk_fraction": "0"}, {"risk_fraction": "1.000001"},
    {"buy_fee_fraction": "1"}, {"sell_fee_fraction": "1"}, {"slippage_fraction": "1"},
    {"entry": "1.001"}, {"lot_size": 1.5}, {"max_liquid_shares": "100"},
])
def test_schema_rejects_invalid_parameters(changes):
    with pytest.raises(ValidationError):
        PositionSizeInput(**{**BASE, **changes})


def test_result_respects_every_deterministic_limit():
    for cash in ("0", "99999", "200000", "500000"):
        for stop in ("500", "900", "999.99"):
            p = PositionSizeInput(**{**BASE, "cash": cash, "stop": stop})
            result = service.calculate(p)
            assert result["shares"] % p.lot_size == 0
            assert result["shares"] <= p.max_liquid_shares
            assert Decimal(result["estimated_entry_cost"]) <= p.cash
            assert Decimal(result["estimated_entry_cost"]) <= p.equity * p.max_allocation_fraction
            assert Decimal(result["estimated_loss_at_stop"]) <= p.equity * p.risk_fraction


def test_route_requires_login_permission_origin_and_valid_stop(monkeypatch):
    from app.main import app
    headers = {"Origin": "http://localhost:5173"}
    client = TestClient(app)
    monkeypatch.setattr(service.auth_service, "current_user", lambda token: None)
    assert client.post("/api/v1/risk/position-size", headers=headers, json=BASE).status_code == 401
    monkeypatch.setattr(service.auth_service, "current_user", lambda token: {"id": 7})
    monkeypatch.setattr(service.auth_repository, "account_permissions", lambda uid: ([], []))
    assert client.post("/api/v1/risk/position-size", headers=headers, json=BASE).status_code == 403
    monkeypatch.setattr(service.auth_repository, "account_permissions", lambda uid: ([], ["risk.calculate"]))
    assert client.post("/api/v1/risk/position-size", json=BASE).status_code == 403
    assert client.post("/api/v1/risk/position-size", headers=headers, json={**BASE, "stop": "1000"}).status_code == 422
    response = client.post("/api/v1/risk/position-size", headers=headers, json=BASE)
    assert response.status_code == 200
    assert response.json()["data"]["lots"] == 1
