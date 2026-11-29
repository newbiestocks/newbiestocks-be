"""Endpoint HTTP dan cookie untuk modul autentikasi."""
from uuid import UUID
from fastapi import APIRouter, Cookie, HTTPException, Query, Request, Response
from app.core.config import get_settings
from app.core.security import hash_token
from . import repository, service
from .schema import ChangePasswordInput, LoginInput, RegisterInput

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
COOKIE = "newbiestock_session"

def check_origin(request):
    # Pemeriksaan origin melindungi operasi yang mengubah sesi.
    if request.headers.get("origin") not in [o.strip() for o in get_settings().cors_origins.split(",")]:
        raise HTTPException(403, "Origin tidak diizinkan")

def check_request(request, identity=None):
    check_origin(request)
    # Jangan mempercayai X-Forwarded-For sebelum proxy tepercaya dikonfigurasi.
    client = request.client.host if request.client else "unknown"
    service.limit_attempts(client, identity)

@router.post("/register", status_code=201)
def register(payload: RegisterInput, request: Request):
    check_request(request, payload.email)
    try:
        service.register(payload.email, payload.password)
    except HTTPException as exc:
        if exc.status_code == 409:
            client = request.client.host if request.client else "unknown"
            service.record_attempts(client, payload.email)
        raise
    client = request.client.host if request.client else "unknown"
    service.record_attempts(client, payload.email)
    return {"data": {"message": "Akun berhasil dibuat. Silakan masuk."}}

@router.post("/login")
def login(payload: LoginInput, request: Request, response: Response):
    check_request(request, payload.email)
    try:
        token, user = service.login(payload.email, payload.password)
    except HTTPException as exc:
        if exc.status_code == 401:
            client = request.client.host if request.client else "unknown"
            service.record_attempts(client, payload.email)
        raise
    request.state.audit_login_actor_id = user['id']
    settings = get_settings()
    response.set_cookie(COOKIE, token, max_age=43200, httponly=True, secure=settings.session_cookie_secure, samesite=settings.session_cookie_samesite, path="/")
    return {"data": user}

@router.get("/me")
def me(newbiestock_session: str | None = Cookie(default=None)):
    user = service.current_user(newbiestock_session)
    if not user:
        raise HTTPException(401, "Silakan login")
    return {"data": user}

@router.post("/logout")
def logout(request: Request, response: Response, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    service.logout(newbiestock_session)
    settings = get_settings()
    response.delete_cookie(COOKIE, path="/", secure=settings.session_cookie_secure, httponly=True, samesite=settings.session_cookie_samesite)
    return {"data": {"status": "logged_out"}}


@router.get("/profile")
def profile(newbiestock_session: str | None = Cookie(default=None)):
    # Tidak menerima user_id dari request agar akun tidak bisa ditukar.
    return {"data": service.account_profile(newbiestock_session)}


@router.post("/password/change")
def change_password(payload: ChangePasswordInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_request(request)  # Origin dan batas percobaan melindungi sandi.
    try:
        service.change_password(newbiestock_session, payload.current_password, payload.new_password)
    except HTTPException as exc:
        if exc.status_code in (400, 422):
            client = request.client.host if request.client else "unknown"
            service.record_attempts(client)
        raise
    return {"data": {"status": "password_changed"}}


@router.get('/sessions')
def sessions(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), newbiestock_session: str | None = Cookie(default=None)):
    user = service.account_profile(newbiestock_session)
    return {'data':repository.list_sessions(user['id'],hash_token(newbiestock_session),limit,offset),'meta':{'limit':limit,'offset':offset}}

@router.delete('/sessions/{session_id}')
def revoke(session_id: UUID, request: Request, response: Response, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    user = service.account_profile(newbiestock_session)
    current = repository.revoke_session(user['id'],session_id,hash_token(newbiestock_session))
    if current is None: raise HTTPException(404, 'Sesi tidak ditemukan')
    if current:
        settings = get_settings()
        response.delete_cookie(COOKIE, path='/', secure=settings.session_cookie_secure, httponly=True, samesite=settings.session_cookie_samesite)
    return {'data':{'revoked':True,'current':current}}
