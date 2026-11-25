"""Endpoint simulasi yang terpisah dari broker dan portfolio nyata."""
from fastapi import APIRouter, Cookie, Query, Request
from app.modules.auth.route import check_origin
from . import repository, service
from .schema import PaperAccountInput, PaperOrderInput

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
