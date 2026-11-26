import json
import subprocess

import pytest

from scripts.market import run_provider_batch as batch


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


def test_run_symbol_records_oserror_and_keeps_retrying(monkeypatch):
    calls = iter([OSError("python unavailable"),
                  subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")])
    monkeypatch.setattr(batch.subprocess, "run", lambda *_args, **_kwargs: next(calls))
    monkeypatch.setattr(batch.time, "sleep", lambda _seconds: None)

    result = batch.run_symbol("BBRI", batch.YAHOO_SOURCE, 1, True, 1, 0)

    assert result["status"] == "ok"
    assert result["attempts"][0]["exit_code"] is None
    assert "python unavailable" in result["attempts"][0]["stderr"]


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
