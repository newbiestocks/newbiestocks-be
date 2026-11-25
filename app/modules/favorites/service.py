"""Verifikasi permission dan proses daftar pantauan."""
from fastapi import HTTPException
from app.modules.auth import service as auth_service
from . import repository

def authorized_user(token):
    user = auth_service.current_user(token)
    if not user:
        raise HTTPException(401, "Silakan login")
    _, permissions = auth_service.repository.account_permissions(user["id"])
    if "favorite.manage" not in permissions:
        raise HTTPException(403, "Anda tidak memiliki izin mengelola daftar pantauan")
    return user["id"]

def list_items(token, limit, offset):
    return repository.list_favorites(authorized_user(token), limit, offset)

def add_item(token, symbol):
    if not repository.add_favorite(authorized_user(token), symbol):
        raise HTTPException(409, "Kode saham sudah ada di daftar")

def remove_item(token, symbol):
    if not repository.remove_favorite(authorized_user(token), symbol):
        raise HTTPException(404, "Kode saham tidak ditemukan")
