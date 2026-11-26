"""Run provider batch only when the persisted global schedule is due."""
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import text
from app.db.connection import get_engine


LOCK_ID = 902341003
REPORT = "/var/lib/newbiestocks/reports/nightly-provider-sync.json"


def schedule_is_due(config, now):
    if not config["enabled"]:
        return False
    if now.time().replace(tzinfo=None) < config["schedule_time"]:
        return False
    return config.get("last_run_local_date") != now.date()


def main():
    engine = get_engine()
    connection = engine.connect()
    locked = False
    try:
        locked = bool(connection.execute(text("SELECT pg_try_advisory_lock(:key)"), {"key": LOCK_ID}).scalar_one())
        if not locked:
            print("Provider scheduler is already running; skip this poll.")
            return 0
        config = connection.execute(text("""
            SELECT enabled, schedule_time, timezone, provider, api_co_id_enabled,
                   yahoo_enabled, max_symbols, expected_symbol_count, max_pages,
                   retries, retry_delay_seconds, symbol_timeout_seconds, pause_seconds,
                   last_run_local_date
            FROM system_market_sync_config WHERE id=1
        """)).mappings().first()
        if config is None:
            raise RuntimeError("Global market sync config is missing; apply migration 032.")
        zone = ZoneInfo(config["timezone"])
        now = datetime.now(zone)
        if not schedule_is_due(config, now):
            print(f"Configured sync not due: enabled={config['enabled']}, local={now:%Y-%m-%d %H:%M %Z}.")
            return 0
        provider = config["provider"]
        if provider == "api.co.id" and not config["api_co_id_enabled"]:
            print("API.co.id is selected but disabled; no provider request was made.")
            return 0
        if provider == "yahoo.finance" and not config["yahoo_enabled"]:
            print("Yahoo is selected but disabled; no provider request was made.")
            return 0

        connection.execute(text("""
            UPDATE system_market_sync_config
            SET last_run_local_date=:run_date, last_run_at=now(), last_run_status='running'
            WHERE id=1
        """), {"run_date": now.date()})
        connection.commit()

        command = [
            sys.executable, "-m", "scripts.market.run_provider_batch",
            "--source", provider,
            "--max-pages", str(config["max_pages"]),
            "--retries", str(config["retries"]),
            "--retry-delay-seconds", str(float(config["retry_delay_seconds"])),
            "--symbol-timeout-seconds", str(config["symbol_timeout_seconds"]),
            "--pause-seconds", str(float(config["pause_seconds"])),
            "--report", REPORT,
        ]
        if provider == "api.co.id":
            command.append("--enable-api-co-id")
        else:
            command.append("--allow-unofficial-yahoo")
        if config["max_symbols"]:
            command.extend(["--max-symbols", str(config["max_symbols"])])
        if config["expected_symbol_count"] is not None:
            command.extend(["--expected-symbol-count", str(config["expected_symbol_count"])])

        print(f"Starting configured provider batch: {provider}, {now:%Y-%m-%d %H:%M %Z}.", flush=True)
        try:
            result = subprocess.run(command, check=False)
            exit_code = result.returncode
            status = "success" if exit_code == 0 else "failed"
        except OSError as exc:
            print(f"Unable to launch provider batch: {exc}", file=sys.stderr, flush=True)
            exit_code = 1
            status = "failed"
        with engine.begin() as update:
            update.execute(text("""
                UPDATE system_market_sync_config
                SET last_run_at=now(), last_run_status=:status
                WHERE id=1
            """), {"status": status})
        return exit_code
    finally:
        if locked:
            try:
                connection.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": LOCK_ID})
            except Exception:
                pass
        connection.close()


if __name__ == "__main__":
    raise SystemExit(main())
