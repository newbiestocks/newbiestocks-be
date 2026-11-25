"""Baca dan tandai notifikasi dalam aplikasi."""
from fastapi import APIRouter, Cookie, HTTPException, Query, Request
from pydantic import BaseModel, Field
from app.modules.auth.route import check_origin
from . import repository, service

router = APIRouter(prefix='/api/v1/notifications', tags=['notifications'])

@router.get('')
def list_notifications(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), newbiestock_session: str | None = Cookie(default=None)):
    uid = service.authorize(newbiestock_session)
    items, unread = repository.list_items(uid, limit, offset)
    return {'data': items, 'meta': {'unread_count': unread, 'limit': limit, 'offset': offset}}

@router.patch('/{notification_id}/read')
def mark_read(notification_id: int, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    uid = service.authorize(newbiestock_session)
    if not repository.mark_read(uid, notification_id): raise HTTPException(404, 'Notifikasi tidak ditemukan')
    return {'data': {'id': notification_id, 'read': True}}


settings_router = APIRouter(prefix='/api/v1/notification-settings', tags=['notifications'])

class NotificationSettingInput(BaseModel):
    in_app_enabled: bool = Field(strict=True)

@settings_router.get('')
def get_settings(newbiestock_session: str | None = Cookie(default=None)):
    uid = service.authorize(newbiestock_session)
    return {'data':{'in_app_enabled':repository.get_setting(uid)}}

@settings_router.put('')
def set_settings(payload: NotificationSettingInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    uid = service.authorize(newbiestock_session)
    return {'data':{'in_app_enabled':repository.set_setting(uid,payload.in_app_enabled)}}


@router.post('/read-all')
def mark_all_read(request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    uid = service.authorize(newbiestock_session)
    return {'data':{'updated':repository.mark_all_read(uid)}}
