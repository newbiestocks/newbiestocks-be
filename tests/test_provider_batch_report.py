import json
from datetime import datetime, timedelta, timezone

from scripts.market.check_provider_batch_report import validate_report


def make_report(now):
    return {
        "finished_at": now.isoformat(),
        "total": 2,
        "succeeded": 2,
        "failed": 0,
        "results": [
            {"symbol": "BBCA", "status": "ok"},
            {"symbol": "BBRI", "status": "ok"},
        ],
    }


def test_report_is_healthy_when_fresh_and_complete():
    now = datetime(2026, 11, 26, 10, 0, tzinfo=timezone.utc)
    assert validate_report(make_report(now), 180, now=now) == []


def test_report_fails_when_stale():
    now = datetime(2026, 11, 26, 10, 0, tzinfo=timezone.utc)
    report = make_report(now - timedelta(hours=4))
    assert any("stale" in error for error in validate_report(report, 180, now=now))


def test_report_fails_when_any_ticker_failed():
    now = datetime(2026, 11, 26, 10, 0, tzinfo=timezone.utc)
    report = make_report(now)
    report["results"][1]["status"] = "failed"
    report["succeeded"] = 1
    report["failed"] = 1
    assert any("ticker(s) failed" in error for error in validate_report(report, 180, now=now))


def test_report_fails_when_counters_do_not_match_results():
    now = datetime(2026, 11, 26, 10, 0, tzinfo=timezone.utc)
    report = make_report(now)
    report["total"] = 945
    assert any("total does not match" in error for error in validate_report(report, 180, now=now))


def test_report_fails_when_selected_count_does_not_match_results():
    now = datetime(2026, 11, 26, 10, 0, tzinfo=timezone.utc)
    report = make_report(now)
    report["selected_count"] = 945
    assert any("selected_count" in error for error in validate_report(report, 180, now=now))


def test_health_check_defers_if_database_batch_is_running(monkeypatch, capsys, tmp_path):
    from contextlib import contextmanager
    from scripts.market import check_provider_batch_report as checker, run_provider_batch as batch

    @contextmanager
    def busy():
        raise batch.BatchAlreadyRunning('sensitive detail')
        yield

    monkeypatch.setattr(batch, 'batch_lock', busy)
    monkeypatch.setattr('sys.argv', ['checker', '--report', str(tmp_path / 'missing.json'), '--respect-batch-lock'])
    checker.main()
    assert 'IN PROGRESS' in capsys.readouterr().out


def test_report_fails_when_universe_count_is_smaller_than_selected():
    now = datetime(2026, 11, 26, 10, 0, tzinfo=timezone.utc)
    report = make_report(now)
    report["universe_count"] = 1
    assert any("universe_count" in error for error in validate_report(report, 180, now=now))
