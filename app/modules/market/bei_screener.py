"""Bounded BEI-only screening; no provider requests or OHLC indicator inference."""
from datetime import date
from decimal import Decimal
from fastapi import Cookie, Request
from pydantic import BaseModel, Field, model_validator
from app.modules.auth.route import check_origin
from . import service
from .bei_screener_repository import screen_rows

class BeiScreenerInput(BaseModel):
    market_date: date | None = None
    min_price: Decimal | None = Field(default=None, ge=0, le=1000000000, allow_inf_nan=False)
    max_price: Decimal | None = Field(default=None, ge=0, le=1000000000, allow_inf_nan=False)
    min_change_pct: Decimal | None = Field(default=None, ge=-100, le=100000, allow_inf_nan=False)
    min_value: Decimal | None = Field(default=None, ge=0, le=1000000000000000000, allow_inf_nan=False)
    min_frequency: int | None = Field(default=None, ge=0, le=1000000000)
    min_volume_ratio: Decimal | None = Field(default=None, ge=0, le=1000000, allow_inf_nan=False)
    rising_20: bool = False
    closing_breakout_20: bool = False
    offset: int = Field(default=0, ge=0, le=100000)

    @model_validator(mode='after')
    def price_range(self):
        if self.min_price is not None and self.max_price is not None and self.min_price > self.max_price:
            raise ValueError('Harga minimum melebihi maksimum')
        return self


def screen(payload):
    params = payload.model_dump()
    rows = screen_rows(params)
    result = []
    for row in rows[:50]:
        item = {key: str(value) if isinstance(value, Decimal) else value for key,value in row.items()}
        reasons = []
        if payload.rising_20: reasons.append('Penutupan menguat dibanding 20 sesi sebelumnya')
        if payload.closing_breakout_20: reasons.append('Melewati penutupan tertinggi 20 sesi sebelumnya')
        if payload.min_volume_ratio is not None: reasons.append('Rasio volume memenuhi batas pilihan')
        item['reasons'] = reasons
        result.append(item)
    return {'data':result, 'meta':{'has_more':len(rows)>50,'offset':payload.offset,'source':'bei.public.eod',
        'description':'21 tanggal BEI terimpor; histori tidak lengkap menghasilkan nilai kosong. Harga belum disesuaikan corporate action.'}}


def register(router):
    @router.post('/bei-eod')
    def run(payload: BeiScreenerInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
        check_origin(request)
        service.authorize(newbiestock_session)
        return screen(payload)
