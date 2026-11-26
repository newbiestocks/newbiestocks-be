"""Endpoint pencatatan portofolio manual, tanpa eksekusi broker."""
from fastapi import APIRouter, Cookie, Query, Request
from app.modules.auth.route import check_origin
from . import journal_repository, repository, service
from .schema import CashInput, JournalInput, PortfolioInput, ReversalInput, TradeInput
from app.modules.market.trailing_schema import TrailingInput

router = APIRouter(prefix="/api/v1/portfolios", tags=["portfolio"])


@router.post('/{portfolio_id}/positions/{symbol}/trailing')
def update_trailing(portfolio_id: int, symbol: str, payload: TrailingInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    import re
    from fastapi import HTTPException
    from app.modules.market import position_trailing
    from app.modules.market.service import authorize as authorize_market
    check_origin(request)
    uid = service.authorize(newbiestock_session, 'portfolio.manage')
    authorize_market(newbiestock_session)
    symbol = symbol.strip().upper()
    if not re.fullmatch(r'[A-Z0-9]{1,12}', symbol):
        raise HTTPException(422, 'Simbol tidak valid')
    return {'data': position_trailing.update(uid, 'portfolio', portfolio_id, symbol, payload.source, payload.peak_price)}


@router.get('/{portfolio_id}/positions/{symbol}/trailing')
def get_trailing(portfolio_id: int, symbol: str, newbiestock_session: str | None = Cookie(default=None)):
    from app.modules.market import position_trailing
    uid = service.authorize(newbiestock_session, 'portfolio.view')
    return {'data': position_trailing.read(uid, 'portfolio', portfolio_id, symbol.strip().upper())}

@router.get("")
def list_portfolios(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), newbiestock_session: str | None = Cookie(default=None)):
    uid = service.authorize(newbiestock_session, 'portfolio.view')
    return {"data": repository.list_portfolios(uid, limit, offset), "meta": {"limit": limit, "offset": offset}}

@router.post("", status_code=201)
def create_portfolio(payload: PortfolioInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    uid = service.authorize(newbiestock_session, 'portfolio.manage')
    return {"data": repository.create_portfolio(uid, payload)}

@router.get("/{portfolio_id}")
def get_portfolio(portfolio_id: int, newbiestock_session: str | None = Cookie(default=None)):
    uid = service.authorize(newbiestock_session, 'portfolio.view')
    return {"data": repository.details(uid, portfolio_id)}

@router.get("/{portfolio_id}/transactions")
def get_transactions(portfolio_id: int, limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), newbiestock_session: str | None = Cookie(default=None)):
    uid = service.authorize(newbiestock_session, 'portfolio.view')
    return {"data": repository.transactions(uid, portfolio_id, limit, offset), "meta": {"limit": limit, "offset": offset}}

@router.post("/{portfolio_id}/transactions", status_code=201)
def create_transaction(portfolio_id: int, payload: TradeInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    uid = service.authorize(newbiestock_session, 'portfolio.manage')
    return {"data": repository.trade(uid, portfolio_id, payload)}



@router.get("/{portfolio_id}/journal")
def get_journal_entries(
    portfolio_id: int,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    newbiestock_session: str | None = Cookie(default=None),
):
    uid = service.authorize(newbiestock_session, "portfolio.view")
    return {
        "data": journal_repository.journal_entries(uid, portfolio_id, limit, offset),
        "meta": {"limit": limit, "offset": offset},
    }


@router.put("/{portfolio_id}/transactions/{transaction_id}/journal")
def save_journal_entry(
    portfolio_id: int,
    transaction_id: int,
    payload: JournalInput,
    request: Request,
    newbiestock_session: str | None = Cookie(default=None),
):
    check_origin(request)
    uid = service.authorize(newbiestock_session, "portfolio.manage")
    return {"data": journal_repository.save_journal_entry(uid, portfolio_id, transaction_id, payload)}


@router.delete("/{portfolio_id}/transactions/{transaction_id}/journal")
def delete_journal_entry(
    portfolio_id: int,
    transaction_id: int,
    request: Request,
    newbiestock_session: str | None = Cookie(default=None),
):
    check_origin(request)
    uid = service.authorize(newbiestock_session, "portfolio.manage")
    return {"data": journal_repository.delete_journal_entry(uid, portfolio_id, transaction_id)}


@router.get("/{portfolio_id}/cash-entries")
def get_cash_entries(portfolio_id: int, limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), newbiestock_session: str | None = Cookie(default=None)):
    uid = service.authorize(newbiestock_session, 'portfolio.view')
    return {"data": repository.cash_entries(uid, portfolio_id, limit, offset), "meta": {"limit": limit, "offset": offset}}

@router.post("/{portfolio_id}/cash-entries", status_code=201)
def create_cash_entry(portfolio_id: int, payload: CashInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    uid = service.authorize(newbiestock_session, 'portfolio.manage')
    return {"data": repository.move_cash(uid, portfolio_id, payload)}


@router.post("/{portfolio_id}/transactions/{transaction_id}/reversal", status_code=201)
def reverse_transaction(portfolio_id: int, transaction_id: int, payload: ReversalInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    uid = service.authorize(newbiestock_session, 'portfolio.manage')
    return {"data": repository.reverse_transaction(uid, portfolio_id, transaction_id, payload)}

@router.post("/{portfolio_id}/cash-entries/{entry_id}/reversal", status_code=201)
def reverse_cash_entry(portfolio_id: int, entry_id: int, payload: ReversalInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    uid = service.authorize(newbiestock_session, 'portfolio.manage')
    return {"data": repository.reverse_cash_entry(uid, portfolio_id, entry_id, payload)}

@router.get("/{portfolio_id}/audit")
def get_audit(portfolio_id: int, limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), newbiestock_session: str | None = Cookie(default=None)):
    uid = service.authorize(newbiestock_session, 'portfolio.view')
    return {"data": repository.audit_log(uid, portfolio_id, limit, offset), "meta": {"limit": limit, "offset": offset}}


@router.get("/{portfolio_id}/valuation")
def get_valuation(portfolio_id: int, source: str = Query(..., min_length=1, max_length=100), newbiestock_session: str | None = Cookie(default=None)):
    uid = service.authorize(newbiestock_session, 'portfolio.view')
    # Valuasi juga memerlukan izin melihat data pasar.
    from app.modules.market.service import authorize as authorize_market
    authorize_market(newbiestock_session)
    return {"data": repository.valuation(uid, portfolio_id, source)}


@router.get("/{portfolio_id}/analytics")
def get_analytics(portfolio_id: int, source: str = Query(..., min_length=1, max_length=100), newbiestock_session: str | None = Cookie(default=None)):
    uid = service.authorize(newbiestock_session, 'portfolio.view')
    from app.modules.market.service import authorize as authorize_market
    authorize_market(newbiestock_session)
    return {"data": repository.analytics(uid, portfolio_id, source)}


@router.get("/{portfolio_id}/performance")
def get_performance_history(
    portfolio_id: int,
    source: str = Query(..., min_length=1, max_length=100),
    limit: int = Query(250, ge=1, le=500),
    newbiestock_session: str | None = Cookie(default=None),
):
    uid = service.authorize(newbiestock_session, 'portfolio.view')
    from app.modules.market.service import authorize as authorize_market
    authorize_market(newbiestock_session)
    return {"data": repository.performance_history(uid, portfolio_id, source, limit)}


@router.get("/{portfolio_id}/risk")
def get_risk_exposure(
    portfolio_id: int,
    source: str = Query(..., min_length=1, max_length=100),
    lookback: int = Query(250, ge=60, le=500),
    newbiestock_session: str | None = Cookie(default=None),
):
    uid = service.authorize(newbiestock_session, 'portfolio.view')
    from app.modules.market.service import authorize as authorize_market
    authorize_market(newbiestock_session)
    return {"data": repository.risk_exposure(uid, portfolio_id, source, lookback)}
