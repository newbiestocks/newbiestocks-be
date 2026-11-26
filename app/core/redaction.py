"""Remove sensitive values from provider diagnostics before persistence."""
import re
import logging
import os
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from urllib.parse import urlsplit, urlunsplit

_URL = re.compile(r"\b(?:https?|postgres(?:ql)?(?:\+\w+)?)://[^\s\"'<>]+", re.I)
_SECRET = re.compile(
    r"(?i)([\"']?(?:authorization|proxy-authorization|x-api-key|api[_-]?key|access[_-]?token|refresh[_-]?token|token|password|passwd|pwd|secret|cookie|set-cookie)[\"']?\s*[:=]\s*)(?:bearer\s+)?(?:[\"'][^\"']*[\"']|[^\s,;&}]+)"
)
_BEARER = re.compile(r"(?i)\bbearer\s+[^\s,;]+")


def redact_provider_output(value):
    """Keep context but remove URLs' userinfo/query and common credential fields."""
    value = str(value or "")
    def redact_url(match):
        try:
            u = urlsplit(match.group())
            host = u.hostname or "redacted"
            if u.port:
                host += f":{u.port}"
            return urlunsplit((u.scheme, host, u.path, "[REDACTED]" if u.query else "", ""))
        except ValueError:
            return "[REDACTED URL]"
    value = _URL.sub(redact_url, value)
    value = _BEARER.sub("Bearer [REDACTED]", value)
    return _SECRET.sub(lambda m: m.group(1) + "[REDACTED]", value)


def provider_diagnostic(value):
    """Allowlist diagnostic metadata; provider output can contain unlabeled secrets."""
    statuses = sorted(set(re.findall(r'(?i)\bHTTP\s+([1-5][0-9]{2})\b', str(value or ''))))
    return '[provider output withheld]' + ((' HTTP ' + ','.join(statuses)) if statuses else '')


@contextmanager
def suppress_untrusted_provider_logs():
    """Suppress untrusted provider library output during a synchronous CLI call."""
    previous = logging.root.manager.disable
    logging.disable(logging.CRITICAL)
    try:
        with open(os.devnull, 'w', encoding='utf-8') as sink, redirect_stdout(sink), redirect_stderr(sink):
            yield
    finally:
        logging.disable(previous)
