"""Client resmi adapter untuk endpoint Daily Api.co.id."""
from datetime import date
import re




class ApiCoIdError(RuntimeError):
    """Kesalahan konfigurasi, HTTP, atau kontrak response provider."""


def parse_daily_payload(payload):
    """Validate the Api.co.id Daily page envelope before consuming its rows."""
    if not isinstance(payload, dict) or payload.get("is_success") is not True:
        # Provider-controlled messages may contain credentials or request URLs.
        raise ApiCoIdError("Response provider tidak sukses atau tidak valid.")
    wrapper = payload.get("data")
    if not isinstance(wrapper, dict):
        raise ApiCoIdError("Envelope data Daily bukan object.")
    page_rows = wrapper.get("data")
    if page_rows is None:
        page_rows = []
    if not isinstance(page_rows, list) or any(not isinstance(row, dict) for row in page_rows):
        raise ApiCoIdError("Format data.data Daily harus berupa array object.")
    meta = wrapper.get("meta")
    if meta is None:
        meta = {}
    if not isinstance(meta, dict):
        raise ApiCoIdError("Metadata Daily bukan object.")
    source_as_of = meta.get("as_of")
    if source_as_of is not None and not isinstance(source_as_of, str):
        raise ApiCoIdError("Metadata as_of Daily harus berupa string.")
    cursor = meta.get("cursor")
    if cursor is not None and (not isinstance(cursor, str) or not cursor.strip()):
        raise ApiCoIdError("Metadata cursor Daily tidak valid.")
    return page_rows, cursor, source_as_of


def fetch_daily(symbol: str, start: date | None = None, end: date | None = None, max_pages: int = 1,
                before_request=None, cursor: str | None = None):
    """Retired adapter: reject before any quota reservation or network access."""
    raise ApiCoIdError("API.co.id sudah dinonaktifkan. Gunakan impor BEI EOD untuk saham.")
