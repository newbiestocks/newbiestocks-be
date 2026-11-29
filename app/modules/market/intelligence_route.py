"""Read-only API for persisted Market Intelligence signals."""
from datetime import date
from fastapi import APIRouter, Cookie, HTTPException, Query, Request, Response

from app.modules.market import intelligence, service

router = APIRouter(prefix="/api/v1/market-intelligence", tags=["market-intelligence"])


@router.get("/signals")
def get_signals(
    signal_date: date | None = None,
    signal: str | None = Query(None, pattern="^(BUY|HOLD|SELL|NO SIGNAL)$"),
    source: str | None = Query(None, min_length=1, max_length=100),
    latest: bool = False,
    include_total: bool = False,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    newbiestock_session: str | None = Cookie(default=None),
):
    service.authorize(newbiestock_session)
    rows = intelligence.list_signals(signal_date, signal, limit + 1, offset, source=source, **({"latest": True} if latest else {}))
    has_more = len(rows) > limit
    meta = {"signal_date": signal_date, "signal": signal, "limit": limit, "offset": offset, "has_more": has_more}
    if include_total:
        meta['total'] = intelligence.count_signals(signal_date, signal, source=source, latest=latest)
    return {"data": rows[:limit], "meta": meta}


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
    source: str | None = Query(None, min_length=1, max_length=100),
    newbiestock_session: str | None = Cookie(default=None),
):
    """Breadth pasar dan kekuatan sektor dari data tersimpan, tanpa memanggil provider."""
    service.authorize(newbiestock_session)
    return {"data": intelligence.market_regime(signal_date, source)}


@router.get("/coverage")
def get_market_coverage(
    signal_date: date | None = None,
    source: str | None = Query(None, min_length=1, max_length=100),
    newbiestock_session: str | None = Cookie(default=None),
):
    service.authorize(newbiestock_session)
    return {"data": intelligence.market_coverage(signal_date, source)}


@router.post("/publish")
def publish_bei_analysis(request: Request, newbiestock_session: str | None = Cookie(default=None)):
    """Publish today's BEI snapshot from stored data; no provider requests or orders."""
    from app.modules.admin import service as admin_service
    from app.modules.auth.route import check_origin
    from .intelligence_publication import publish_current_bei
    check_origin(request)
    admin_service.authorize(newbiestock_session, 'role.manage')
    return {'data': publish_current_bei()}


@router.get('/publication-status')
def get_publication_status(response: Response, newbiestock_session: str | None = Cookie(default=None)):
    service.authorize(newbiestock_session)
    from .intelligence_publication import publication_status
    response.headers['Cache-Control'] = 'no-store'
    return {'data': publication_status()}
