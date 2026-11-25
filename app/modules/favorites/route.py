"""Endpoint daftar pantauan pribadi."""
from fastapi import APIRouter, Cookie, HTTPException, Query, Request
from pydantic import ValidationError
from app.modules.auth.route import check_origin
from . import service
from .schema import FavoriteInput

router = APIRouter(prefix="/api/v1/favorites", tags=["favorites"])

@router.get("")
def get_favorites(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), newbiestock_session: str | None = Cookie(default=None)):
    return {"data": service.list_items(newbiestock_session, limit, offset), "meta": {"limit": limit, "offset": offset}}

@router.post("", status_code=201)
def add_favorite(payload: FavoriteInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    service.add_item(newbiestock_session, payload.symbol)
    return {"data": {"symbol": payload.symbol}}

@router.delete("/{symbol}")
def delete_favorite(symbol: str, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    try:
        value = FavoriteInput(symbol=symbol)
    except ValidationError:
        raise HTTPException(422, "Kode saham tidak valid") from None
    service.remove_item(newbiestock_session, value.symbol)
    return {"data": {"symbol": value.symbol}}
