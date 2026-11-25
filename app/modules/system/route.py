"""Status data yang hanya bisa diakses dengan izin pasar."""
from fastapi import APIRouter, Cookie
from app.modules.market.service import authorize
from . import repository

router = APIRouter(prefix='/api/v1/system', tags=['system'])

@router.get('/data-status')
def get_data_status(newbiestock_session: str | None = Cookie(default=None)):
    authorize(newbiestock_session)
    return {'data':repository.data_status()}
