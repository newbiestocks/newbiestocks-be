"""Read-only API for persisted Market Intelligence signals."""
from datetime import date
from fastapi import APIRouter, Cookie, HTTPException, Query

from app.modules.market import intelligence, service

router = APIRouter(prefix="/api/v1/market-intelligence", tags=["market-intelligence"])


@router.get("/signals")
def get_signals(
    signal_date: date | None = None,
    signal: str | None = Query(None, pattern="^(BUY|HOLD|SELL|NO SIGNAL)$"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    newbiestock_session: str | None = Cookie(default=None),
):
    service.authorize(newbiestock_session)
    rows = intelligence.list_signals(signal_date, signal, limit + 1, offset)
    has_more = len(rows) > limit
    return {"data": rows[:limit], "meta": {"signal_date": signal_date, "signal": signal, "limit": limit, "offset": offset, "has_more": has_more}}


@router.get("/signals/{symbol}")
def get_symbol_signal(
    symbol: str,
    signal_date: date | None = None,
    newbiestock_session: str | None = Cookie(default=None),
):
    service.authorize(newbiestock_session)
    symbol = symbol.strip().upper()
    if not symbol or len(symbol) > 16 or not all(c.isalnum() or c in ".^-" for c in symbol):
        raise HTTPException(422, "Simbol tidak valid")
    rows = intelligence.list_signals(signal_date, None, 200, 0, symbol=symbol)
    selected = [row for row in rows if row["symbol"] == symbol]
    if not selected:
        raise HTTPException(404, "Sinyal belum tersedia untuk simbol dan tanggal tersebut")
    return {"data": selected}

@router.get("/market-regime")
def get_market_regime(
    signal_date: date | None = None,
    source: str = Query("api.co.id", min_length=1, max_length=100),
    newbiestock_session: str | None = Cookie(default=None),
):
    """Breadth pasar dan kekuatan sektor dari data tersimpan, tanpa memanggil provider."""
    service.authorize(newbiestock_session)
    return {"data": intelligence.market_regime(signal_date, source)}


@router.get("/coverage")
def get_market_coverage(
    signal_date: date | None = None,
    newbiestock_session: str | None = Cookie(default=None),
):
    service.authorize(newbiestock_session)
    return {"data": intelligence.market_coverage(signal_date)}
