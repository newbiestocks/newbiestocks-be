"""Otorisasi dan aturan akses modul portofolio."""
from fastapi import HTTPException
from app.modules.auth import service as auth_service
from app.modules.auth import repository as auth_repository

def authorize(token, permission):
    user = auth_service.current_user(token)
    if not user: raise HTTPException(401, "Silakan login")
    _, permissions = auth_repository.account_permissions(user['id'])
    if permission not in permissions: raise HTTPException(403, "Anda tidak memiliki izin portofolio")
    return user['id']
