"""Endpoint simulasi ukuran posisi."""
from fastapi import APIRouter, Cookie, Request
from app.modules.auth.route import check_origin
from . import service
from .schema import PositionSizeInput

router = APIRouter(prefix='/api/v1/risk', tags=['risk'])

@router.post('/position-size')
def position_size(payload: PositionSizeInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    service.authorize(newbiestock_session)
    return {'data': service.calculate(payload)}
