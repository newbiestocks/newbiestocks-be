"""Metadata model saja; tidak menyediakan prediksi atau confidence."""
from fastapi import APIRouter, Cookie, HTTPException, Query
from . import repository, service

router = APIRouter(prefix='/api/v1/models',tags=['models'])

@router.get('')
def list_models(limit: int = Query(20,ge=1,le=100), offset: int = Query(0,ge=0), newbiestock_session: str | None = Cookie(default=None)):
    service.authorize(newbiestock_session)
    return {'data':repository.list_models(limit,offset),'meta':{'limit':limit,'offset':offset}}

@router.get('/{model_id}')
def get_model(model_id: int,newbiestock_session: str | None = Cookie(default=None)):
    service.authorize(newbiestock_session)
    model = repository.get_model(model_id)
    if not model: raise HTTPException(404,'Model tidak ditemukan')
    return {'data':model}
