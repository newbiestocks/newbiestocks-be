"""Aturan pendaftaran, autentikasi, dan pembatasan percobaan."""
from datetime import datetime, timedelta, timezone
import hashlib
import re
import secrets
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from app.core.security import hash_password, hash_token
from . import repository

DUMMY_HASH = hash_password(secrets.token_urlsafe(24))  # Biaya verifikasi untuk akun yang tidak ada.

def limit_attempts(client):
    now = datetime.now(timezone.utc)
    client_hash = hashlib.sha256(client.encode()).hexdigest()
    if repository.count_attempt(client_hash, now, now - timedelta(minutes=15)) > 10:
        raise HTTPException(429, "Terlalu banyak percobaan. Coba lagi nanti.")

def register(email, password):
    email = email.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(422, "Format email tidak valid")
    try:
        repository.create_user(email, hash_password(password))
    except IntegrityError:
        raise HTTPException(409, "Email sudah terdaftar") from None

def login(email, password):
    token = secrets.token_urlsafe(32)
    user = repository.authenticate_and_create_session(email.strip().lower(), password, DUMMY_HASH, hash_token(token), datetime.now(timezone.utc) + timedelta(hours=12))
    return token, user

def current_user(token):
    if not token or len(token) > 256:
        return None
    return repository.find_session_user(hash_token(token))

def logout(token):
    if token and len(token) <= 256:
        repository.delete_session(hash_token(token))


def account_profile(token):
    """Hanya mengembalikan profil pemilik sesi yang masih aktif."""
    user = current_user(token)
    if not user:
        raise HTTPException(401, "Silakan login")
    roles, permissions = repository.account_permissions(user["id"])
    if "account.view" not in permissions:
        raise HTTPException(403, "Anda tidak memiliki izin melihat akun")
    return {**user, "roles": roles, "permissions": permissions}


def change_password(token, current_password, new_password):
    # Memastikan izin profil sebelum mutasi akun yang terikat token aktif.
    account_profile(token)
    repository.change_password(hash_token(token), current_password, new_password)
