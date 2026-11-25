"""Client resmi adapter untuk endpoint Daily Api.co.id."""
from datetime import date
import re
from urllib.parse import urljoin

import httpx

from app.core.config import get_settings


class ApiCoIdError(RuntimeError):
    """Kesalahan konfigurasi, HTTP, atau kontrak response provider."""


def fetch_daily(symbol: str, start: date | None = None, end: date | None = None, max_pages: int = 1):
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
    next_cursor = None
    source_as_of = None
    with httpx.Client(timeout=httpx.Timeout(20.0, connect=10.0), follow_redirects=False) as client:
        while pages < max_pages:
            if next_cursor:
                params["cursor"] = next_cursor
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
            if not isinstance(payload, dict) or payload.get("is_success") is not True:
                message = payload.get("message", "Response provider tidak sukses") if isinstance(payload, dict) else "Response provider tidak valid"
                raise ApiCoIdError(str(message)[:300])

            wrapper = payload.get("data") or {}
            page_rows = wrapper.get("data") or []
            if not isinstance(page_rows, list):
                raise ApiCoIdError("Format data.data Daily bukan array.")
            rows.extend(page_rows)
            meta = wrapper.get("meta") or {}
            source_as_of = meta.get("as_of") or source_as_of
            next_cursor = meta.get("cursor")
            pages += 1
            if not next_cursor:
                break

    return rows, pages, bool(next_cursor), source_as_of
