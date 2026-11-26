"""Endpoint simulasi yang terpisah dari broker dan portfolio nyata."""
from fastapi import APIRouter, Cookie, Query, Request
from app.modules.auth.route import check_origin
from . import repository, service
from .schema import PaperAccountInput, PaperOrderInput
from app.modules.market.trailing_schema import TrailingInput

router = APIRouter(prefix='/api/v1/paper/accounts', tags=['paper'])

@router.get('')
def list_accounts(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), newbiestock_session: str | None = Cookie(default=None)):
    uid = service.authorize(newbiestock_session, 'trading.history')
    return {'data': repository.list_accounts(uid, limit, offset), 'meta': {'limit': limit, 'offset': offset}}

@router.post('', status_code=201)
def create_account(payload: PaperAccountInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    uid = service.authorize(newbiestock_session, 'trading.paper')
    return {'data': repository.create_account(uid, payload)}

@router.get('/{account_id}')
def get_account(account_id: int, newbiestock_session: str | None = Cookie(default=None)):
    uid = service.authorize(newbiestock_session, 'trading.history')
    return {'data': repository.account_details(uid, account_id)}

@router.get('/{account_id}/orders')
def get_orders(account_id: int, limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), newbiestock_session: str | None = Cookie(default=None)):
    uid = service.authorize(newbiestock_session, 'trading.history')
    return {'data': repository.orders(uid, account_id, limit, offset), 'meta': {'limit': limit, 'offset': offset}}

@router.post('/{account_id}/orders', status_code=201)
def create_order(account_id: int, payload: PaperOrderInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    uid = service.authorize(newbiestock_session, 'trading.paper')
    return {'data': repository.order(uid, account_id, payload)}


@router.post('/{account_id}/positions/{symbol}/trailing')
def update_trailing(account_id: int, symbol: str, payload: TrailingInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    import re
    from app.modules.market import position_trailing
    from app.modules.market.service import authorize as authorize_market
    check_origin(request)
    uid = service.authorize(newbiestock_session, 'trading.paper')
    authorize_market(newbiestock_session)
    symbol = symbol.strip().upper()
    if not re.fullmatch(r'[A-Z0-9]{1,12}', symbol):
        from fastapi import HTTPException
        raise HTTPException(422, 'Simbol tidak valid')
    return {'data': position_trailing.update(uid, 'paper', account_id, symbol, payload.source, payload.peak_price)}


@router.get('/{account_id}/positions/{symbol}/trailing')
def get_trailing(account_id: int, symbol: str, newbiestock_session: str | None = Cookie(default=None)):
    from app.modules.market import position_trailing
    uid = service.authorize(newbiestock_session, 'trading.history')
    return {'data': position_trailing.read(uid, 'paper', account_id, symbol.strip().upper())}
