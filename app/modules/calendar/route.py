"""Kalender yang dibatasi permission data pasar."""

from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Cookie, HTTPException, Query
from app.modules.market.service import authorize
from . import repository

router = APIRouter(prefix="/api/v1/calendar", tags=["calendar"])


@router.get("")
def list_calendar(
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    newbiestock_session: str | None = Cookie(default=None),
):
    authorize(newbiestock_session)
    if (start and start.utcoffset() is None) or (end and end.utcoffset() is None):
        raise HTTPException(422, "Tanggal harus menyertakan zona waktu")
    start = start or datetime.now(timezone.utc)
    if not 1900 <= start.year <= 9998 or (end and not 1900 <= end.year <= 9998):
        raise HTTPException(422, "Tahun kalender di luar rentang")
    end = end or start + timedelta(days=90)
    if end <= start or end - start > timedelta(days=366):
        raise HTTPException(422, "Rentang kalender tidak valid atau melebihi 366 hari")
    return {
        "data": repository.list_events(start, end, limit, offset),
        "meta": {"start": start, "end": end, "limit": limit, "offset": offset},
    }
