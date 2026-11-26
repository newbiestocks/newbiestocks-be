import json
from contextlib import nullcontext
import subprocess

import pytest

from scripts.market import run_provider_batch as batch


@pytest.fixture(autouse=True)
def bypass_database_lock_for_unit_tests(monkeypatch):
    monkeypatch.setattr(batch, "batch_lock", lambda: nullcontext())


def test_run_symbol_retries_then_succeeds(monkeypatch):
    calls = []
    outcomes = [
        subprocess.CompletedProcess(args=[], returncode=1, stdout="", stderr="temporary"),
        subprocess.CompletedProcess(args=[], returncode=0, stdout="ok", stderr=""),
    ]

    def fake_run(command, **kwargs):
        calls.append(command)
        return outcomes.pop(0)

    monkeypatch.setattr(batch.subprocess, "run", fake_run)
    monkeypatch.setattr(batch.time, "sleep", lambda _seconds: None)

    result = batch.run_symbol("BBCA", batch.API_SOURCE, 2, False, 1, 0)

    assert result["status"] == "ok"
    assert len(result["attempts"]) == 2
    assert calls[0][calls[0].index("--source") + 1] == "api.co.id"
    assert "--incremental" in calls[0]
    assert "--allow-unofficial-yahoo" not in calls[0]


def test_run_symbol_records_timeout_and_keeps_retrying(monkeypatch):
    calls = iter([subprocess.TimeoutExpired(cmd=["sync"], timeout=10, stderr="provider hung"),
                  subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")])

    def fake_run(*_args, **_kwargs):
        outcome = next(calls)
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    monkeypatch.setattr(batch.subprocess, "run", fake_run)
    monkeypatch.setattr(batch.time, "sleep", lambda _seconds: None)

    result = batch.run_symbol("BBRI", batch.API_SOURCE, 1, False, 1, 0, timeout_seconds=10)

    assert result["status"] == "ok"
    assert result["attempts"][0]["timed_out"] is True
    assert "Timeout after 10 seconds" in result["attempts"][0]["stderr"]


def test_run_symbol_records_oserror_and_keeps_retrying(monkeypatch):
    calls = iter([OSError("python unavailable"),
                  subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")])

    def fake_run(*_args, **_kwargs):
        outcome = next(calls)
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    monkeypatch.setattr(batch.subprocess, "run", fake_run)
    monkeypatch.setattr(batch.time, "sleep", lambda _seconds: None)

    result = batch.run_symbol("BBRI", batch.YAHOO_SOURCE, 1, True, 1, 0)

    assert result["status"] == "ok"
    assert result["attempts"][0]["exit_code"] is None
    assert result["attempts"][0]["stderr"] == "[provider output withheld]"


def test_main_requires_explicit_provider_opt_in(monkeypatch, tmp_path):
    universe = tmp_path / "universe.csv"
    universe.write_text("ticker\nBBCA\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["run_provider_batch", str(universe)])

    with pytest.raises(SystemExit) as exc:
        batch.main()

    assert exc.value.code == 2


def test_main_continues_after_symbol_failure_and_writes_report(monkeypatch, tmp_path):
    universe = tmp_path / "universe.csv"
    universe.write_text("ticker\nBBCA\nBBRI\n", encoding="utf-8")
    report_path = tmp_path / "reports" / "run.json"
    monkeypatch.setattr("sys.argv", [
        "run_provider_batch", str(universe), "--source", "yahoo.finance",
        "--allow-unofficial-yahoo", "--pause-seconds", "0",
        "--retry-delay-seconds", "0", "--report", str(report_path),
    ])
    monkeypatch.setattr(batch, "read_symbols", lambda _path: ["BBCA", "BBRI"])
    seen = []

    def fake_run_symbol(symbol, *_args):
        seen.append(symbol)
        return {"symbol": symbol, "status": "failed" if symbol == "BBCA" else "ok", "attempts": []}

    monkeypatch.setattr(batch, "run_symbol", fake_run_symbol)

    with pytest.raises(SystemExit) as exc:
        batch.main()

    assert exc.value.code == 1
    assert seen == ["BBCA", "BBRI"]
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["total"] == 2
    assert report["succeeded"] == 1
    assert report["failed"] == 1
    assert report["results"][0]["symbol"] == "BBCA"
    assert "finished_at" in report


def test_read_active_symbols_uses_only_active_database_universe(monkeypatch):
    class FakeResult:
        def scalars(self):
            return self

        def all(self):
            return ["BBCA", "BBRI"]

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def execute(self, statement):
            assert "is_active = TRUE" in str(statement)
            return FakeResult()

    class FakeEngine:
        def connect(self):
            return FakeConnection()

    monkeypatch.setattr(batch, "get_engine", lambda: FakeEngine())
    assert batch.read_active_symbols() == ["BBCA", "BBRI"]


def test_main_uses_database_universe_when_file_is_omitted(monkeypatch, tmp_path):
    report_path = tmp_path / "db-run.json"
    monkeypatch.setattr("sys.argv", [
        "run_provider_batch", "--source", "yahoo.finance",
        "--allow-unofficial-yahoo", "--pause-seconds", "0",
        "--retry-delay-seconds", "0", "--report", str(report_path),
    ])
    monkeypatch.setattr(batch, "read_active_symbols", lambda: ["BBCA"])
    monkeypatch.setattr(batch, "run_symbol", lambda symbol, *_args: {
        "symbol": symbol, "status": "ok", "attempts": [],
    })

    with pytest.raises(SystemExit) as exc:
        batch.main()

    assert exc.value.code == 0
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["universe"] == "idx_issuer_universe (database)"
    assert report["results"][0]["symbol"] == "BBCA"


def test_main_rejects_unexpected_universe_size_before_provider_calls(monkeypatch, tmp_path):
    universe = tmp_path / "universe.csv"
    universe.write_text("ticker\\nBBCA\\nBBRI\\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", [
        "run_provider_batch", str(universe), "--source", "yahoo.finance",
        "--allow-unofficial-yahoo", "--expected-symbol-count", "945",
    ])
    monkeypatch.setattr(batch, "read_symbols", lambda _path: ["BBCA", "BBRI"])
    monkeypatch.setattr(batch, "run_symbol", lambda *_args: pytest.fail("provider must not be called"))
    with pytest.raises(SystemExit) as exc:
        batch.main()
    assert exc.value.code == 2


def test_main_rejects_duplicate_symbols_before_provider_calls(monkeypatch, tmp_path):
    universe = tmp_path / "universe.csv"
    universe.write_text("ticker\\nBBCA\\nBBRI\\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", [
        "run_provider_batch", str(universe), "--source", "yahoo.finance",
        "--allow-unofficial-yahoo",
    ])
    monkeypatch.setattr(batch, "read_symbols", lambda _path: ["BBCA", "bbca"])
    monkeypatch.setattr(batch, "run_symbol", lambda *_args: pytest.fail("provider must not be called"))
    with pytest.raises(SystemExit) as exc:
        batch.main()
    assert exc.value.code == 2


def test_main_normalizes_symbols_before_sync(monkeypatch, tmp_path):
    universe = tmp_path / "universe.csv"
    universe.write_text("ticker\\nbbca\\n", encoding="utf-8")
    report_path = tmp_path / "normalized.json"
    monkeypatch.setattr("sys.argv", [
        "run_provider_batch", str(universe), "--source", "yahoo.finance",
        "--allow-unofficial-yahoo", "--pause-seconds", "0",
        "--report", str(report_path),
    ])
    monkeypatch.setattr(batch, "read_symbols", lambda _path: [" bbca "])
    seen = []
    monkeypatch.setattr(batch, "run_symbol", lambda symbol, *_args: (
        seen.append(symbol) or {"symbol": symbol, "status": "ok", "attempts": []}
    ))
    with pytest.raises(SystemExit) as exc:
        batch.main()
    assert exc.value.code == 0
    assert seen == ["BBCA"]
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["universe_count"] == 1
    assert report["selected_count"] == 1


def test_main_rejects_malformed_ticker_before_provider_calls(monkeypatch, tmp_path):
    universe = tmp_path / "universe.csv"
    universe.write_text("ticker\\nBBCA\\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", [
        "run_provider_batch", str(universe), "--source", "yahoo.finance",
        "--allow-unofficial-yahoo",
    ])
    monkeypatch.setattr(batch, "read_symbols", lambda _path: ["BBCA/INVALID"])
    monkeypatch.setattr(batch, "run_symbol", lambda *_args: pytest.fail("provider must not be called"))
    with pytest.raises(SystemExit) as exc:
        batch.main()
    assert exc.value.code == 2
