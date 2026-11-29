"""Metadata model saja; tidak menyediakan prediksi atau confidence."""
from datetime import datetime, timezone
from fastapi import APIRouter, Cookie, HTTPException, Query
from . import repository, service

router = APIRouter(prefix='/api/v1/models',tags=['models'])

@router.get('')
def list_models(limit: int = Query(20,ge=1,le=100), offset: int = Query(0,ge=0), newbiestock_session: str | None = Cookie(default=None)):
    service.authorize(newbiestock_session)
    return {'data':repository.list_models(limit,offset),'meta':{'limit':limit,'offset':offset}}

@router.get('/readiness')
def model_readiness(newbiestock_session: str | None = Cookie(default=None)):
    """Report stored data coverage, not validated training sample readiness."""
    service.authorize(newbiestock_session)
    return {'data': repository.data_readiness()}


@router.get('/{model_id}')
def get_model(model_id: int,newbiestock_session: str | None = Cookie(default=None)):
    service.authorize(newbiestock_session)
    model = repository.get_model(model_id)
    if not model: raise HTTPException(404,'Model tidak ditemukan')
    return {'data':model}


@router.get('/{model_id}/preview')
def preview_model(
    model_id: int,
    as_of: datetime | None = None,
    newbiestock_session: str | None = Cookie(default=None),
):
    now = datetime.now(timezone.utc)
    if as_of and (as_of.utcoffset() is None or as_of > now):
        raise HTTPException(422, 'Waktu acuan harus memiliki zona waktu dan tidak di masa depan')
    return {'data': service.preview(newbiestock_session, model_id, as_of or now)}


@router.post("/train")
def train_research_model(
    symbol: str = Query(..., min_length=1, max_length=16),
    source: str = Query(..., min_length=1, max_length=100),
    cutoff: datetime | None = None,
    newbiestock_session: str | None = Cookie(default=None),
):
    """Train one symbol/source using point-in-time historical observations."""
    now = datetime.now(timezone.utc)
    selected_cutoff = cutoff or now
    if selected_cutoff.utcoffset() is None or selected_cutoff > now:
        raise HTTPException(422, "Cutoff wajib memiliki zona waktu dan tidak boleh di masa depan")
    return {"data": service.train_research_model(newbiestock_session, symbol, source, selected_cutoff)}
