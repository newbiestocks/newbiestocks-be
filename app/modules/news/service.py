"""Periksa akses untuk berita."""
from fastapi import HTTPException
from app.modules.auth import repository as auth_repository
from app.modules.auth import service as auth_service

def authorize(token):
    user = auth_service.current_user(token)
    if not user: raise HTTPException(401, 'Silakan login')
    _, permissions = auth_repository.account_permissions(user['id'])
    if 'news.view' not in permissions: raise HTTPException(403, 'Anda tidak memiliki izin melihat berita')
    return user['id']
