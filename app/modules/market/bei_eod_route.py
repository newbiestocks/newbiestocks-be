"""Authenticated read-only API for public BEI EOD summaries."""
import re
from datetime import date
from fastapi import APIRouter, Cookie, HTTPException, Query
from . import service
from .bei_eod_repository import list_summaries

router = APIRouter(prefix="/api/v1/market/bei-eod", tags=["market-bei-eod"])


@router.get("")
def get_bei_eod_summaries(
    symbol: str | None = Query(None, max_length=16),
    start: date | None = None,
    end: date | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    newbiestock_session: str | None = Cookie(default=None),
):
    """Return imported BEI EOD summary rows; this is not intraday/OHLC data."""
    service.authorize(newbiestock_session)
    normalized = symbol.strip().upper() if symbol else None
    if normalized and not re.fullmatch(r"[A-Z0-9.^-]{1,16}", normalized):
        raise HTTPException(422, "Simbol tidak valid")
    if start and end and start > end:
        raise HTTPException(422, "Tanggal awal melebihi tanggal akhir")
    rows = list_summaries(normalized, start, end, limit, offset)
    return {
        "data": rows,
        "meta": {
            "source": "bei.public.eod",
            "data_status": "historical",
            "market_data_type": "eod_summary",
            "symbol": normalized,
            "limit": limit,
            "offset": offset,
        },
    }
