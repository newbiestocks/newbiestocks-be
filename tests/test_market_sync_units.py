"""Check safe relationships between the shipped, inactive systemd templates."""
from pathlib import Path


def test_health_and_batch_share_exclusive_nonblocking_lock():
    units = Path(__file__).resolve().parents[1] / 'deploy' / 'systemd'
    batch = (units / 'newbiestocks-market-sync.service').read_text(encoding='utf-8')
    health = (units / 'newbiestocks-market-sync-health.service').read_text(encoding='utf-8')
    batch_command = next(line for line in batch.splitlines() if line.startswith('ExecStart='))
    health_command = next(line for line in health.splitlines() if line.startswith('ExecStart='))
    lock = '/run/lock/newbiestocks-market-sync.lock'
    assert '/usr/bin/flock -n ' in batch_command and lock in batch_command
    assert '/usr/bin/flock -n -E 0 ' in health_command and lock in health_command
    assert '--respect-batch-lock' in health_command
    assert 'TimeoutStartSec=6h' in batch
    assert 'ReadWritePaths=/var/lib/newbiestocks /run/lock' in health
