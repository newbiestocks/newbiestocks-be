import subprocess

from app.core.redaction import redact_provider_output
from scripts.market import run_provider_batch


def test_sensitive_fields_and_url_are_removed():
    text = ('HTTP 401 Authorization: Bearer secretbearer password=hunter2 '
            'api_key="key123" https://user:pass@example.com/path?token=querysecret '
            'postgresql://dbuser:dbpass@localhost/db')
    safe = redact_provider_output(text)
    for secret in ('secretbearer', 'hunter2', 'key123', 'user:pass', 'querysecret', 'dbpass', 'dbuser'):
        assert secret not in safe
    assert 'HTTP 401' in safe and 'example.com/path' in safe


def test_subprocess_diagnostics_are_redacted_before_report(monkeypatch):
    monkeypatch.setattr(subprocess, 'run', lambda *args, **kwargs: subprocess.CompletedProcess(
        args=[], returncode=1, stdout='unlabelled-secretvalue', stderr='HTTP 401 password=secretpass'))
    result = run_provider_batch.run_symbol('BBCA', 'api.co.id', 1, False, 0, 0)
    assert 'secretvalue' not in repr(result)
    assert 'secretpass' not in repr(result)
    assert result['attempts'][0]['exit_code'] == 1
    assert 'HTTP 401' in result['attempts'][0]['stderr']


def test_provider_response_message_is_not_raised():
    import pytest
    from app.modules.market.providers.api_co_id import ApiCoIdError, parse_daily_payload
    with pytest.raises(ApiCoIdError) as exc:
        parse_daily_payload({'is_success': False, 'message': 'unlabelled-sensitive-value'})
    assert 'unlabelled-sensitive-value' not in str(exc.value)


def test_provider_library_output_is_suppressed_and_logging_restored(capsys):
    import logging
    from app.core.redaction import suppress_untrusted_provider_logs
    previous = logging.root.manager.disable
    with suppress_untrusted_provider_logs():
        print('unlabelled-sensitive-output')
        logging.getLogger('provider').error('unlabelled-sensitive-log')
    captured = capsys.readouterr()
    assert 'unlabelled-sensitive' not in captured.out + captured.err
    assert logging.root.manager.disable == previous


def test_sync_cli_never_exposes_provider_exception(monkeypatch, capsys):
    import pytest
    import sys
    from scripts.market import sync_market
    from app.modules.market.providers.api_co_id import ApiCoIdError

    monkeypatch.setattr(sys, 'argv', ['sync_market', 'BBCA', '--source', 'api.co.id'])
    monkeypatch.setattr(sync_market, 'load_sync_checkpoint', lambda *args: None)
    monkeypatch.setattr(sync_market, 'record_provider_sync', lambda *args, **kwargs: None)
    def fail(*args, **kwargs):
        print('unlabelled-stdout-secret')
        raise ApiCoIdError('HTTP 401 password=unlabelled-password token=unlabelled-token')
    monkeypatch.setattr(sync_market, 'fetch_api_daily', fail)
    with pytest.raises(SystemExit) as exc:
        sync_market.main()
    captured = capsys.readouterr()
    output = str(exc.value) + captured.out + captured.err
    assert 'unlabelled-' not in output
    assert 'HTTP 401' in output
