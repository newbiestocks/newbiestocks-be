"""Check lock and report behavior of the current systemd templates."""
from pathlib import Path


def test_scheduler_batch_and_health_use_separate_safe_guards():
    root = Path(__file__).resolve().parents[1]
    units = root / 'deploy' / 'systemd'
    batch = (units / 'newbiestocks-market-sync.service').read_text(encoding='utf-8')
    health = (units / 'newbiestocks-market-sync-health.service').read_text(encoding='utf-8')
    timer = (units / 'newbiestocks-market-sync-health.timer').read_text(encoding='utf-8')
    scheduler = (root / 'scripts' / 'market' / 'run_configured_provider_sync.py').read_text(encoding='utf-8')
    runner = (root / 'scripts' / 'market' / 'run_provider_batch.py').read_text(encoding='utf-8')
    batch_command = next(line for line in batch.splitlines() if line.startswith('ExecStart='))
    health_command = next(line for line in health.splitlines() if line.startswith('ExecStart='))
    assert '/usr/bin/flock -n /run/lock/newbiestocks-market-sync.lock' in batch_command
    assert 'pg_try_advisory_lock(:key)' in scheduler
    assert "pg_try_advisory_lock(hashtextextended('newbiestocks-provider-batch', 0))" in runner
    assert 'check_provider_batch_report' in health_command
    assert '--report /var/lib/newbiestocks/reports/nightly-provider-sync.json' in health_command
    assert 'OnCalendar=*-*-* *:0/30:00' in timer
    assert 'TimeoutStartSec=6h' in batch
    assert 'ReadWritePaths=/var/lib/newbiestocks' in health
