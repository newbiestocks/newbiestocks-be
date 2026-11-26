"""Super-admin API for persistent market sync configuration."""
from datetime import time
from typing import Literal
from fastapi import APIRouter, Cookie, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.modules.auth.route import check_origin
from app.modules.admin import service
from . import repository

router = APIRouter(prefix="/api/v1/admin/market-sync-config", tags=["market-sync-config"])


class MarketSyncConfigInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool | None = None
    schedule_time: time | None = None
    timezone: str | None = Field(default=None, min_length=1, max_length=64)
    provider: Literal["api.co.id", "yahoo.finance"] | None = None
    api_co_id_enabled: bool | None = None
    yahoo_enabled: bool | None = None
    max_symbols: int | None = Field(default=None, ge=0, le=2000)
    expected_symbol_count: int | None = Field(default=None, ge=1, le=2000)
    max_pages: int | None = Field(default=None, ge=1, le=20)
    retries: int | None = Field(default=None, ge=0, le=10)
    retry_delay_seconds: float | None = Field(default=None, ge=0, le=3600)
    symbol_timeout_seconds: int | None = Field(default=None, ge=30, le=7200)
    pause_seconds: float | None = Field(default=None, ge=0, le=300)
    health_check_enabled: bool | None = None
    health_max_age_minutes: int | None = Field(default=None, ge=60, le=10080)

    @field_validator("schedule_time")
    @classmethod
    def minute_precision(cls, value):
        if value is not None and value.second != 0:
            raise ValueError("Jadwal harus menggunakan presisi menit")
        return value


@router.get("")
def get_market_sync_config(newbiestock_session: str | None = Cookie(default=None)):
    service.authorize(newbiestock_session, "market.sync.config.manage")
    return {"data": repository.get_config()}


@router.put("")
def update_market_sync_config(
    payload: MarketSyncConfigInput,
    request: Request,
    newbiestock_session: str | None = Cookie(default=None),
):
    check_origin(request)
    actor = service.authorize(newbiestock_session, "market.sync.config.manage")
    if not payload.model_fields_set:
        raise HTTPException(422, "Tidak ada konfigurasi yang diubah")
    changes = payload.model_dump(exclude_unset=True)
    nullable_fields = {"expected_symbol_count"}
    invalid_nulls = [key for key, value in changes.items() if value is None and key not in nullable_fields]
    if invalid_nulls:
        detail = ", ".join(invalid_nulls)
        raise HTTPException(422, f"Field tidak boleh kosong: {detail}")
    if "schedule_time" in changes and changes["schedule_time"] is not None:
        changes["schedule_time"] = changes["schedule_time"]
    return {"data": repository.update_config(actor, changes)}
