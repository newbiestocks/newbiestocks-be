from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import pytest
from pydantic import ValidationError

from app.modules.market_sync_config.route import MarketSyncConfigInput
from scripts.market.run_configured_provider_sync import schedule_is_due


def test_runtime_config_accepts_editable_schedule_and_batch_values():
    config = MarketSyncConfigInput(
        enabled=True,
        schedule_time="19:15",
        timezone="Asia/Jakarta",
        provider="api.co.id",
        api_co_id_enabled=True,
        max_symbols=5,
        expected_symbol_count=945,
        max_pages=2,
        retries=3,
        retry_delay_seconds=10,
        symbol_timeout_seconds=1200,
        pause_seconds=2,
        health_check_enabled=True,
        health_max_age_minutes=1800,
    )
    assert config.schedule_time == time(19, 15)
    assert config.max_symbols == 5
    assert config.expected_symbol_count == 945


@pytest.mark.parametrize("payload", [
    {"provider": "unknown.provider"},
    {"max_pages": 21},
    {"retries": 11},
    {"symbol_timeout_seconds": 10},
    {"health_max_age_minutes": 10},
    {"unrecognized_setting": True},
])
def test_runtime_config_rejects_invalid_or_unknown_values(payload):
    with pytest.raises(ValidationError):
        MarketSyncConfigInput(**payload)


def test_runtime_schedule_is_not_due_when_disabled():
    now = datetime(2026, 11, 26, 20, 0, tzinfo=ZoneInfo("Asia/Jakarta"))
    config = {"enabled": False, "schedule_time": time(18, 30), "last_run_local_date": None}
    assert schedule_is_due(config, now) is False


def test_runtime_schedule_waits_until_configured_local_time():
    now = datetime(2026, 11, 26, 18, 29, tzinfo=ZoneInfo("Asia/Jakarta"))
    config = {"enabled": True, "schedule_time": time(18, 30), "last_run_local_date": None}
    assert schedule_is_due(config, now) is False


def test_runtime_schedule_runs_once_after_configured_time_per_local_date():
    now = datetime(2026, 11, 26, 18, 35, tzinfo=ZoneInfo("Asia/Jakarta"))
    config = {"enabled": True, "schedule_time": time(18, 30), "last_run_local_date": None}
    assert schedule_is_due(config, now) is True
    config["last_run_local_date"] = date(2026, 11, 26)
    assert schedule_is_due(config, now) is False
