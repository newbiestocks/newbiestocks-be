"""Client resmi adapter untuk endpoint Daily Api.co.id."""
from datetime import date
import re
from urllib.parse import urljoin

import httpx

from app.core.config import get_settings
from app.modules.market.quota import ApiCoIdQuotaExceeded, reserve_api_co_id_hit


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


def fetch_daily(symbol: str, start: date | None = None, end: date | None = None, max_pages: int = 1, before_request=None, cursor: str | None = None):
    if not re.fullmatch(r"[A-Z0-9.^-]{1,16}", symbol):
        raise ValueError("Kode saham tidak valid")
    settings = get_settings()
    if not settings.idx_api_key:
        raise ApiCoIdError(
            "API key belum dikonfigurasi. Isi DEVELOPMENT_IDX_API_KEY di file .env."
        )
    if not 1 <= max_pages <= 20:
        raise ValueError("max_pages harus antara 1 dan 20")

    base = settings.idx_api_base_url.rstrip("/") + "/"
    url = urljoin(base, f"idx/v2/chart/daily/{symbol}")
    headers = {"x-api-co-id": settings.idx_api_key}
    params = {"timeframe": "1d", "order": "asc"}
    if start:
        params["from"] = start.isoformat()
    if end:
        params["to"] = end.isoformat()

    rows = []
    pages = 0
    next_cursor = cursor
    if next_cursor is not None and (not isinstance(next_cursor, str) or not next_cursor.strip()):
        raise ValueError("cursor awal pagination tidak valid")
    source_as_of = None
    requested_cursors = set()
    with httpx.Client(timeout=httpx.Timeout(20.0, connect=10.0), follow_redirects=False) as client:
        while pages < max_pages:
            if next_cursor:
                if next_cursor in requested_cursors:
                    raise ApiCoIdError("Provider mengulang cursor pagination; sinkronisasi dihentikan untuk mencegah request duplikat.")
                requested_cursors.add(next_cursor)
                params["cursor"] = next_cursor
            try:
                # Reserve atomically before each outbound page request; fail closed.
                (before_request or reserve_api_co_id_hit)()
            except ApiCoIdQuotaExceeded:
                raise ApiCoIdError("Kuota Api.co.id tidak tersedia; request tidak dikirim.") from None
            try:
                response = client.get(url, headers=headers, params=params)
            except httpx.HTTPError as exc:
                raise ApiCoIdError(f"Koneksi ke Api.co.id gagal ({type(exc).__name__}).") from None
            if response.status_code == 401:
                raise ApiCoIdError("Api.co.id menolak API key (401). Periksa key di dashboard.")
            if response.status_code == 402:
                raise ApiCoIdError("Endpoint memerlukan paket/kuota yang sesuai (402).")
            if response.status_code == 429:
                raise ApiCoIdError("Kuota atau rate limit Api.co.id tercapai (429). Hentikan sinkronisasi.")
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                raise ApiCoIdError(f"Api.co.id mengembalikan HTTP {exc.response.status_code}.") from None
            try:
                payload = response.json()
            except ValueError as exc:
                raise ApiCoIdError("Provider mengembalikan response bukan JSON.") from exc
            page_rows, next_cursor, page_as_of = parse_daily_payload(payload)
            rows.extend(page_rows)
            source_as_of = page_as_of or source_as_of
            pages += 1
            if not next_cursor:
                break

    return rows, pages, next_cursor, source_as_of
