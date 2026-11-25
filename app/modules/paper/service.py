"""Autoriza??o akun paper trading; tidak pernah mengirim order nyata."""
from fastapi import HTTPException
from app.modules.auth import repository as auth_repository
from app.modules.auth import service as auth_service

def authorize(token, permission):
    user = auth_service.current_user(token)
    if not user: raise HTTPException(401, 'Silakan login')
    _, permissions = auth_repository.account_permissions(user['id'])
    if permission not in permissions: raise HTTPException(403, 'Anda tidak memiliki izin paper trading')
    return user['id']
