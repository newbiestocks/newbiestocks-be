"""Endpoint backtest pribadi dan hasil tersimpan."""
from fastapi import APIRouter, Cookie, Query, Request
from app.modules.auth.route import check_origin
from . import repository, service
from .schema import BacktestInput

router = APIRouter(prefix='/api/v1/backtests', tags=['backtest'])

@router.post('', status_code=201)
def run_backtest(payload: BacktestInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    return {'data':service.run(newbiestock_session, payload)}

@router.get('')
def list_backtests(limit: int = Query(20,ge=1,le=100), offset: int = Query(0,ge=0), newbiestock_session: str | None = Cookie(default=None)):
    uid = service.authorize(newbiestock_session)
    return {'data':repository.list_runs(uid, limit, offset), 'meta':{'limit':limit,'offset':offset}}

@router.get('/{run_id}')
def get_backtest(run_id: int, newbiestock_session: str | None = Cookie(default=None)):
    uid = service.authorize(newbiestock_session)
    return {'data':repository.get_run(uid, run_id)}
