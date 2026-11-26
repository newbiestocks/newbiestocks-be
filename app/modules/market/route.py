"""Endpoint data historis dengan permission backend."""
from datetime import date, datetime, timezone
import re
from fastapi import APIRouter, Body, Cookie, HTTPException, Query
from . import repository, service
from .quota import ApiCoIdQuotaExceeded, get_api_co_id_usage

router = APIRouter(prefix="/api/v1/market", tags=["market"])


@router.get('/issuers')
def get_issuers(q: str | None = Query(None, max_length=80), limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), newbiestock_session: str | None = Cookie(default=None)):
    """Active issuer master from operator-imported BEI files."""
    service.authorize(newbiestock_session)
    query = q.strip().upper() if q else None
    return {'data': repository.issuers(limit, offset, query), 'meta': {'source': 'bei.issuer.master', 'limit': limit, 'offset': offset}}

@router.get("/overview")
def overview(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), newbiestock_session: str | None = Cookie(default=None)):
    service.authorize(newbiestock_session)
    return {"data": repository.latest(limit, offset), "meta": {"limit": limit, "offset": offset}}


stocks_router = APIRouter(prefix="/api/v1/stocks", tags=["stocks"])

@stocks_router.get("")
def get_symbols(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), newbiestock_session: str | None = Cookie(default=None)):
    service.authorize(newbiestock_session)
    return {"data": repository.symbols(limit, offset), "meta": {"limit": limit, "offset": offset}}

@stocks_router.get("/{symbol}/prices")
def get_prices(symbol: str, start: date | None = None, end: date | None = None, source: str | None = Query(None, max_length=100), limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), newbiestock_session: str | None = Cookie(default=None)):
    service.authorize(newbiestock_session)
    symbol = symbol.strip().upper()
    if not re.fullmatch(r"[A-Z0-9.^-]{1,16}", symbol): raise HTTPException(422, "Simbol tidak valid")
    if start and end and start > end: raise HTTPException(422, "Tanggal awal melebihi tanggal akhir")
    return {"data": repository.history(symbol, start, end, source, limit, offset), "meta": {"limit": limit, "offset": offset, "symbol": symbol}}


@stocks_router.get("/{symbol}/indicators")
def get_indicators(symbol: str, source: str = Query(..., min_length=1, max_length=100), newbiestock_session: str | None = Cookie(default=None)):
    service.authorize(newbiestock_session)
    symbol = symbol.strip().upper()
    if not re.fullmatch(r"[A-Z0-9.^-]{1,16}", symbol): raise HTTPException(422, "Simbol tidak valid")
    result = service.technical_indicators(symbol, source)
    if result is None: raise HTTPException(404, "Data untuk simbol dan sumber tidak ditemukan")
    return {"data": result}


@stocks_router.get("/{symbol}/fundamentals")
def get_fundamentals(symbol: str, source: str | None = Query(None,max_length=100), as_of: datetime | None = None, limit: int = Query(20,ge=1,le=100), offset: int = Query(0,ge=0), newbiestock_session: str | None = Cookie(default=None)):
    service.authorize(newbiestock_session)
    symbol = symbol.strip().upper()
    if not re.fullmatch(r'[A-Z0-9.^-]{1,16}',symbol): raise HTTPException(422, 'Simbol tidak valid')
    now = datetime.now(timezone.utc)
    if as_of and (as_of.utcoffset() is None or as_of > now): raise HTTPException(422, 'Waktu acuan harus memiliki zona waktu dan tidak di masa depan')
    cutoff = as_of or now
    return {'data':repository.fundamentals(symbol,source,cutoff,limit,offset),'meta':{'symbol':symbol,'as_of':cutoff,'limit':limit,'offset':offset}}


@router.get("/provider-quota")
def provider_quota(newbiestock_session: str | None = Cookie(default=None)):
    """Meter lokal Api.co.id; bukan laporan billing resmi provider."""
    service.authorize(newbiestock_session)
    try:
        return {"data": get_api_co_id_usage()}
    except ApiCoIdQuotaExceeded:
        raise HTTPException(503, "Meter kuota belum tersedia; periksa migrasi database.") from None


@router.get("/data-status")
def data_status(
    source: str = Query("api.co.id", min_length=1, max_length=100),
    stale_after_days: int = Query(5, ge=1, le=30),
    newbiestock_session: str | None = Cookie(default=None),
):
    """Status kesegaran data tersimpan; endpoint ini tidak memanggil provider."""
    service.authorize(newbiestock_session)
    return {"data": repository.data_freshness(source, stale_after_days)}

@stocks_router.get("/{symbol}/fundamentals/summary")
def get_fundamental_summary(
    symbol: str,
    source: str | None = Query(None, max_length=100),
    as_of: datetime | None = None,
    newbiestock_session: str | None = Cookie(default=None),
):
    """Nilai terakhir per metrik yang sudah tersedia pada waktu acuan."""
    service.authorize(newbiestock_session)
    symbol = symbol.strip().upper()
    if not re.fullmatch(r"[A-Z0-9.^-]{1,16}", symbol):
        raise HTTPException(422, "Simbol tidak valid")
    now = datetime.now(timezone.utc)
    if as_of and (as_of.utcoffset() is None or as_of > now):
        raise HTTPException(422, "Waktu acuan harus memiliki zona waktu dan tidak di masa depan")
    cutoff = as_of or now
    return {"data": repository.fundamental_summary(symbol, source, cutoff)}


@stocks_router.get("/{symbol}/fundamentals/score")
def get_fundamental_score(
    symbol: str,
    source: str | None = Query(None, max_length=100),
    as_of: datetime | None = None,
    newbiestock_session: str | None = Cookie(default=None),
):
    """Skor heuristik fundamental per sumber dari data point-in-time."""
    service.authorize(newbiestock_session)
    symbol = symbol.strip().upper()
    if not re.fullmatch(r"[A-Z0-9.^-]{1,16}", symbol):
        raise HTTPException(422, "Simbol tidak valid")
    now = datetime.now(timezone.utc)
    if as_of and (as_of.utcoffset() is None or as_of > now):
        raise HTTPException(422, "Waktu acuan harus memiliki zona waktu dan tidak di masa depan")
    cutoff = as_of or now
    return {"data": service.fundamental_score(symbol, source, cutoff)}


@router.get("/sources")
def get_data_sources(
    data_type: str = Query("prices", pattern="^(prices|fundamentals)$"),
    newbiestock_session: str | None = Cookie(default=None),
):
    """Daftar sumber yang memang sudah mempunyai data di database."""
    service.authorize(newbiestock_session)
    return {"data": repository.available_sources(data_type), "meta": {"data_type": data_type}}


@stocks_router.get("/{symbol}/prices/compare")
def compare_prices(
    symbol: str,
    source_a: str = Query(..., min_length=1, max_length=100),
    source_b: str = Query(..., min_length=1, max_length=100),
    start: date | None = None,
    end: date | None = None,
    limit: int = Query(250, ge=1, le=500),
    newbiestock_session: str | None = Cookie(default=None),
):
    """Bandingkan harga penutupan tersimpan pada tanggal yang sama; tidak memanggil provider."""
    service.authorize(newbiestock_session)
    symbol = symbol.strip().upper()
    if not re.fullmatch(r"[A-Z0-9.^-]{1,16}", symbol):
        raise HTTPException(422, "Simbol tidak valid")
    if source_a == source_b:
        raise HTTPException(422, "Pilih dua sumber yang berbeda")
    if start and end and start > end:
        raise HTTPException(422, "Tanggal awal melebihi tanggal akhir")
    available = {item["id"] for item in repository.available_sources("prices")}
    if source_a not in available or source_b not in available:
        raise HTTPException(422, "Sumber harga belum memiliki data tersimpan")
    return {"data": repository.compare_price_sources(symbol, source_a, source_b, start, end, limit)}


@stocks_router.post("/{symbol}/trading-plan")
def create_trading_plan(
    symbol: str,
    payload: dict = Body(...),
    source: str = Query(..., min_length=1, max_length=100),
    newbiestock_session: str | None = Cookie(default=None),
):
    """Hitung level risiko berbasis ATR dari histori tersimpan; tidak mengirim order."""
    service.authorize(newbiestock_session)
    symbol = symbol.strip().upper()
    if not re.fullmatch(r"[A-Z0-9.^-]{1,16}", symbol):
        raise HTTPException(422, "Simbol tidak valid")
    from .risk_management import calculate_trading_plan
    entry_price = payload.get("entry_price")
    peak_price = payload.get("peak_price")
    try:
        rows = repository.recent_closes(symbol, source, limit=20)
        result = calculate_trading_plan(rows, entry_price, peak_price)
    except (TypeError, ValueError, ArithmeticError) as exc:
        raise HTTPException(422, str(exc)) from exc
    if result is None:
        raise HTTPException(422, "Histori OHLC belum cukup untuk menghitung ATR 14.")
    return {"data": {"symbol": symbol, "source": source, **result}}
