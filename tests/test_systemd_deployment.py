from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SYSTEMD = ROOT / "deploy" / "systemd"


def parse_unit(path):
    sections = {}
    current = None
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1]
            sections.setdefault(current, {})
            continue
        assert current is not None, f"directive outside section in {path}"
        key, separator, value = line.partition("=")
        assert separator, f"invalid directive in {path}: {line}"
        sections[current][key] = value
    return sections


def test_service_template_uses_external_runtime_configuration():
    unit = parse_unit(SYSTEMD / "newbiestocks-market-sync.service")
    service = unit["Service"]
    assert service["Type"] == "oneshot"
    assert service["EnvironmentFile"] == "/etc/newbiestocks/market-sync.env"
    command = service["ExecStart"]
    assert "/usr/bin/flock -n /run/lock/newbiestocks-market-sync.lock" in command
    for setting in ("$MARKET_SYNC_SOURCE", "$MARKET_SYNC_PROVIDER_FLAGS",
                    "$MARKET_SYNC_MAX_PAGES", "$MARKET_SYNC_RETRIES",
                    "$MARKET_SYNC_RETRY_DELAY_SECONDS",
                    "$MARKET_SYNC_SYMBOL_TIMEOUT_SECONDS",
                    "$MARKET_SYNC_PAUSE_SECONDS", "$MARKET_SYNC_MAX_SYMBOLS",
                    "$MARKET_SYNC_REPORT"):
        assert setting in command
    assert service["NoNewPrivileges"] == "true"
    assert service["ProtectSystem"] == "strict"
    assert service["ProtectHome"] == "true"
    assert "/var/lib/newbiestocks" in service["ReadWritePaths"]


def test_runtime_configuration_example_covers_provider_and_health_settings():
    config = (SYSTEMD / "market-sync.env.example").read_text(encoding="utf-8")
    for setting in ("MARKET_SYNC_SOURCE=", "MARKET_SYNC_PROVIDER_FLAGS=",
                    "MARKET_SYNC_MAX_PAGES=", "MARKET_SYNC_RETRIES=",
                    "MARKET_SYNC_SYMBOL_TIMEOUT_SECONDS=", "MARKET_SYNC_REPORT=",
                    "MARKET_SYNC_HEALTH_MAX_AGE_MINUTES="):
        assert setting in config


def test_timer_template_is_wib_scheduled_and_persistent():
    unit = parse_unit(SYSTEMD / "newbiestocks-market-sync.timer")
    timer = unit["Timer"]
    assert timer["OnCalendar"] == "*-*-* 18:30:00"
    assert timer["Persistent"] == "true"
    assert timer["Unit"] == "newbiestocks-market-sync.service"
    assert "Asia/Jakarta" in (SYSTEMD / "newbiestocks-market-sync.timer").read_text(encoding="utf-8")


def test_health_service_uses_configurable_report_checker_and_freshness_threshold():
    unit = parse_unit(SYSTEMD / "newbiestocks-market-sync-health.service")
    service = unit["Service"]
    assert service["Type"] == "oneshot"
    command = service["ExecStart"]
    assert "scripts.market.check_provider_batch_report" in command
    assert "$MARKET_SYNC_REPORT" in command
    assert "$MARKET_SYNC_HEALTH_MAX_AGE_MINUTES" in command
    assert service["NoNewPrivileges"] == "true"
    assert service["ProtectSystem"] == "strict"


def test_health_timer_runs_after_nightly_sync_window():
    unit = parse_unit(SYSTEMD / "newbiestocks-market-sync-health.timer")
    timer = unit["Timer"]
    assert timer["OnCalendar"] == "*-*-* 22:00:00"
    assert timer["Persistent"] == "true"
    assert timer["Unit"] == "newbiestocks-market-sync-health.service"
