"""Endpoint baca berita hasil sinkronisasi; tidak mengakses provider saat request."""
from fastapi import APIRouter, Cookie, Query
from . import repository, service

router = APIRouter(prefix='/api/v1/news', tags=['news'])

@router.get('')
def list_news(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), newbiestock_session: str | None = Cookie(default=None)):
    service.authorize(newbiestock_session)
    rows, sync, providers = repository.list_articles(limit, offset)
    return {'data': rows, 'meta': {'limit': limit, 'offset': offset, 'provider_status': sync, 'provider_statuses': providers}}
