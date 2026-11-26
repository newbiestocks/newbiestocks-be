"""Validate freshness and completeness of a nightly provider batch report."""
import argparse
import json
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from pathlib import Path


def validate_report(report, max_age_minutes, now=None):
    now = now or datetime.now(timezone.utc)
    errors = []
    try:
        finished_at = datetime.fromisoformat(report["finished_at"])
        if finished_at.tzinfo is None:
            errors.append("finished_at must include a timezone")
        else:
            age = now - finished_at.astimezone(timezone.utc)
            if age < timedelta(seconds=-60):
                errors.append("report timestamp is in the future")
            elif age > timedelta(minutes=max_age_minutes):
                errors.append(f"report is stale ({int(age.total_seconds() // 60)} minutes old)")
    except (KeyError, TypeError, ValueError):
        errors.append("finished_at is missing or invalid")

    results = report.get("results")
    if not isinstance(results, list) or not results:
        errors.append("results must be a non-empty array")
        results = []
    actual_succeeded = sum(item.get("status") == "ok" for item in results if isinstance(item, dict))
    actual_failed = sum(item.get("status") == "failed" for item in results if isinstance(item, dict))
    if actual_succeeded + actual_failed != len(results):
        errors.append("results contain an unknown or malformed status")
    if report.get("total") != len(results):
        errors.append("total does not match results length")
    if "selected_count" in report and report.get("selected_count") != len(results):
        errors.append("selected_count does not match results length")
    if "universe_count" in report:
        universe_count = report.get("universe_count")
        if not isinstance(universe_count, int) or universe_count < len(results):
            errors.append("universe_count is invalid or smaller than selected results")
        expected_count = report.get("expected_symbol_count")
        if expected_count is not None and universe_count != expected_count:
            errors.append("universe_count does not match expected_symbol_count")
    if report.get("succeeded") != actual_succeeded:
        errors.append("succeeded count does not match results")
    if report.get("failed") != actual_failed:
        errors.append("failed count does not match results")
    if actual_failed:
        errors.append(f"{actual_failed} ticker(s) failed")
    return errors


def main():
    parser = argparse.ArgumentParser(description="Periksa freshness dan hasil nightly provider sync.")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--max-age-minutes", type=int, default=180)
    parser.add_argument("--respect-batch-lock", action="store_true", help="Tunda pemeriksaan saat batch database masih berjalan")
    args = parser.parse_args()
    if args.max_age_minutes <= 0:
        parser.error("--max-age-minutes harus lebih besar dari nol")
    from scripts.market.run_provider_batch import BatchAlreadyRunning, batch_lock
    try:
        with batch_lock() if args.respect_batch_lock else nullcontext():
            check_report(args, parser)
    except BatchAlreadyRunning:
        print("IN PROGRESS: batch provider masih berjalan; pemeriksaan report ditunda.")
    except Exception as exc:
        parser.exit(1, f"UNHEALTHY: pemeriksaan gagal ({type(exc).__name__}); detail disembunyikan.\n")


def check_report(args, parser):
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        parser.exit(1, f"UNHEALTHY: laporan tidak dapat dibaca: {exc}\n")
    if not isinstance(report, dict):
        parser.exit(1, "UNHEALTHY: format laporan harus berupa object JSON\n")
    errors = validate_report(report, args.max_age_minutes)
    if errors:
        parser.exit(1, "UNHEALTHY: " + "; ".join(errors) + "\n")
    print(
        f"HEALTHY: {report['succeeded']}/{report['total']} ticker berhasil; "
        f"source={report.get('source', 'unknown')}; finished_at={report['finished_at']}"
    )


if __name__ == "__main__":
    main()
