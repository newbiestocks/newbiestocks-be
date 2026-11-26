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


def test_service_template_has_safe_single_instance_provider_command():
    unit = parse_unit(SYSTEMD / "newbiestocks-market-sync.service")
    service = unit["Service"]
    assert service["Type"] == "oneshot"
    assert service["EnvironmentFile"] == "/etc/newbiestocks/market-sync.env"
    assert "/usr/bin/flock -n /run/lock/newbiestocks-market-sync.lock" in service["ExecStart"]
    assert "scripts.market.run_configured_provider_sync" in service["ExecStart"]
    assert service["NoNewPrivileges"] == "true"
    assert service["ProtectSystem"] == "strict"
    assert service["ProtectHome"] == "true"
    assert "/var/lib/newbiestocks" in service["ReadWritePaths"]


def test_timer_template_is_wib_scheduled_and_persistent():
    unit = parse_unit(SYSTEMD / "newbiestocks-market-sync.timer")
    timer = unit["Timer"]
    assert timer["OnCalendar"] == "*-*-* *:0/5:00"
    assert timer["Persistent"] == "true"
    assert timer["Unit"] == "newbiestocks-market-sync.service"
    assert "five minutes" in (SYSTEMD / "newbiestocks-market-sync.timer").read_text(encoding="utf-8")


def test_health_service_uses_report_checker_and_freshness_threshold():
    unit = parse_unit(SYSTEMD / "newbiestocks-market-sync-health.service")
    service = unit["Service"]
    assert service["Type"] == "oneshot"
    assert "scripts.market.check_provider_batch_report" in service["ExecStart"]
    assert "--report /var/lib/newbiestocks/reports/nightly-provider-sync.json" in service["ExecStart"]
    assert service["NoNewPrivileges"] == "true"
    assert service["ProtectSystem"] == "strict"


def test_health_timer_runs_after_nightly_sync_window():
    unit = parse_unit(SYSTEMD / "newbiestocks-market-sync-health.timer")
    timer = unit["Timer"]
    assert timer["OnCalendar"] == "*-*-* *:0/30:00"
    assert timer["Persistent"] == "true"
    assert timer["Unit"] == "newbiestocks-market-sync-health.service"
