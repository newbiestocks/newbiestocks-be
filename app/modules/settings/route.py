"""Endpoint pengaturan tema dengan isolasi pengguna."""
from typing import Literal
from fastapi import APIRouter, Cookie, HTTPException, Request
from pydantic import BaseModel
from app.modules.auth import repository as auth_repository
from app.modules.auth import service as auth_service
from app.modules.auth.route import check_origin
from . import repository

router = APIRouter(prefix='/api/v1/settings',tags=['settings'])

class ThemeInput(BaseModel):
    theme: Literal['light','dark']

def authorized_user(token):
    user = auth_service.current_user(token)
    if not user: raise HTTPException(401,'Silakan login')
    _, permissions = auth_repository.account_permissions(user['id'])
    if 'settings.manage' not in permissions: raise HTTPException(403,'Anda tidak memiliki izin pengaturan')
    return user['id']

@router.get('')
def get_settings(newbiestock_session: str | None = Cookie(default=None)):
    uid = authorized_user(newbiestock_session)
    return {'data':{'theme':repository.get_theme(uid)}}

@router.put('')
def update_settings(payload: ThemeInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    uid = authorized_user(newbiestock_session)
    return {'data':{'theme':repository.set_theme(uid,payload.theme)}}
