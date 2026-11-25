"""Aturan pendaftaran, autentikasi, dan pembatasan percobaan."""
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import re
import secrets
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from app.core.config import get_settings
from app.core.security import hash_password, hash_token
from . import repository

DUMMY_HASH = hash_password(secrets.token_urlsafe(24))  # Biaya verifikasi untuk akun yang tidak ada.

def _attempt_hash(value):
    """HMAC mencegah tebakan offline terhadap email/IP dari tabel auth_attempt."""
    secret = get_settings().app_secret_key.encode("utf-8")
    return hmac.new(secret, value.encode("utf-8"), hashlib.sha256).hexdigest()

def limit_attempts(client, identity=None):
    """Batasi per alamat klien dan, bila tersedia, per identitas akun.

    Kunci dipisahkan domainnya. Nilai IP/email tidak disimpan mentah dan
    digest HMAC tidak dapat dicocokkan tanpa APP_SECRET_KEY.
    """
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=15)
    keys = [f"client:{client or 'unknown'}"]
    if identity:
        normalized_identity = identity.strip().lower()
        if normalized_identity:
            keys.append(f"identity:{normalized_identity}")

    attempts = [
        repository.get_attempt_count(_attempt_hash(key), cutoff)
        for key in keys
    ]
    if any(count >= 10 for count in attempts):
        raise HTTPException(429, "Terlalu banyak percobaan gagal. Coba lagi nanti.")


def record_failed_attempts(client, identity=None):
    """Catat hanya kegagalan login; login sukses tidak menghabiskan kuota."""
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=15)
    keys = [f"client:{client or 'unknown'}"]
    if identity:
        normalized_identity = identity.strip().lower()
        if normalized_identity:
            keys.append(f"identity:{normalized_identity}")
    for key in keys:
        repository.record_attempt(_attempt_hash(key), now, cutoff)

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
