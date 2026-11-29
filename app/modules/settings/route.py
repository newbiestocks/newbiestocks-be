"""Endpoint pengaturan akun dengan isolasi pengguna."""
from typing import Literal
from fastapi import APIRouter, Cookie, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from app.modules.auth import repository as auth_repository
from app.modules.auth import service as auth_service
from app.modules.auth.route import check_origin
from app.modules.market import repository as market_repository
from . import repository

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])


class SettingsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    theme: Literal["light", "dark"] | None = None
    price_source: str | None = None
    fundamental_source: str | None = None
    primary_provider: Literal["bei_delayed", "bei.public.eod"] | None = None
    api_co_id_enabled: bool | None = None
    api_co_id_mode: Literal["candidate", "watchlist", "all", "manual"] | None = None
    api_co_id_verify: bool | None = None
    api_co_id_auto: bool | None = None
    api_co_id_max_candidates: int | None = Field(default=None, ge=1, le=50)


def authorized_user(token):
    user = auth_service.current_user(token)
    if not user:
        raise HTTPException(401, "Silakan login")
    _, permissions = auth_repository.account_permissions(user["id"])
    if "settings.manage" not in permissions:
        raise HTTPException(403, "Anda tidak memiliki izin pengaturan")
    return user["id"]


def _validate_source(source, data_type):
    if source is None:
        return
    if not source.strip() or len(source) > 100:
        raise HTTPException(422, "Sumber data tidak valid")
    available = market_repository.available_sources(data_type)
    if source not in {item["id"] for item in available}:
        raise HTTPException(422, f"Sumber {data_type} belum memiliki data tersimpan")


@router.get("")
def get_settings(newbiestock_session: str | None = Cookie(default=None)):
    uid = authorized_user(newbiestock_session)
    return {"data": repository.get_settings(uid)}


@router.put("")
def update_settings(
    payload: SettingsInput,
    request: Request,
    newbiestock_session: str | None = Cookie(default=None),
):
    check_origin(request)
    if not payload.model_fields_set:
        raise HTTPException(422, "Tidak ada pengaturan yang diubah")
    uid = authorized_user(newbiestock_session)
    if any(getattr(payload, key) for key in ("api_co_id_enabled", "api_co_id_verify", "api_co_id_auto")):
        raise HTTPException(422, "API.co.id sudah dinonaktifkan; saham hanya memakai BEI EOD")
    result = repository.get_settings(uid)
    if "theme" in payload.model_fields_set:
        if payload.theme is None:
            raise HTTPException(422, "Tema tidak boleh kosong")
        result["theme"] = repository.set_theme(uid, payload.theme)
    source_fields = {"price_source", "fundamental_source"}
    if payload.model_fields_set & source_fields:
        price_source = payload.price_source if "price_source" in payload.model_fields_set else result["price_source"]
        fundamental_source = payload.fundamental_source if "fundamental_source" in payload.model_fields_set else result["fundamental_source"]
        _validate_source(price_source, "prices")
        _validate_source(fundamental_source, "fundamentals")
        result.update(repository.set_source_preferences(uid, price_source, fundamental_source))
    provider_fields = {
        "primary_provider", "api_co_id_enabled", "api_co_id_mode",
        "api_co_id_verify", "api_co_id_auto", "api_co_id_max_candidates",
    }
    if payload.model_fields_set & provider_fields:
        values = {key: getattr(payload, key) for key in provider_fields if key in payload.model_fields_set}
        result.update(repository.set_market_provider_preferences(uid, values))
    return {"data": result}
