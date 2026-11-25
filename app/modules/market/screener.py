"""Filter indikator historis, bukan pembangkit rekomendasi."""
import re
from decimal import Decimal
from typing import Literal
from fastapi import APIRouter, Cookie, HTTPException, Request
from pydantic import BaseModel, Field, field_validator, model_validator
from app.modules.auth.route import check_origin
from . import repository, service

router = APIRouter(prefix='/api/v1/screener', tags=['screener'])

class ScreenerInput(BaseModel):
    source: str = Field(min_length=1,max_length=100)
    trend: Literal['above','below','any'] = 'any'
    min_rsi: Decimal = Field(default=Decimal('0'),ge=0,le=100,max_digits=8,decimal_places=4)
    max_rsi: Decimal = Field(default=Decimal('100'),ge=0,le=100,max_digits=8,decimal_places=4)
    after: str = Field(default='',max_length=16)
    @field_validator('source')
    @classmethod
    def clean_source(cls,value):
        value = value.strip()
        if not value: raise ValueError('Sumber wajib diisi')
        return value
    @field_validator('after')
    @classmethod
    def clean_after(cls,value):
        value = value.strip().upper()
        if value and not re.fullmatch(r'[A-Z0-9.^-]{1,16}',value): raise ValueError('Cursor tidak valid')
        return value
    @model_validator(mode='after')
    def validate_rsi(self):
        if self.min_rsi > self.max_rsi: raise ValueError('RSI minimum melebihi maksimum')
        return self

@router.post('/run')
def run_screener(payload: ScreenerInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    service.authorize(newbiestock_session)
    groups, more = repository.screener_rows(payload.source, payload.after)
    result = []; insufficient = 0
    for symbol, rows in groups:
        info = service.calculate_indicators(symbol,payload.source,rows)
        rsi = info['rsi_14']; sma5 = info['averages']['sma_5']; sma20 = info['averages']['sma_20']
        if rsi is None or (payload.trend != 'any' and (sma5 is None or sma20 is None)):
            insufficient += 1
            continue
        if not payload.min_rsi <= Decimal(rsi) <= payload.max_rsi: continue
        if payload.trend == 'above' and Decimal(sma5) <= Decimal(sma20): continue
        if payload.trend == 'below' and Decimal(sma5) >= Decimal(sma20): continue
        result.append({'symbol':symbol, 'rsi_14':rsi, 'sma_5':sma5, 'sma_20':sma20, 'source':payload.source, 'latest_date':info['latest_date'], 'source_timestamp':info['latest_source_timestamp'], 'fetched_at':info['latest_fetched_at'], 'data_status':'historical'})
    return {'data':result, 'meta':{'processed':len(groups),'insufficient':insufficient,'next_cursor':groups[-1][0] if more and groups else None,'description':'Filter historis, bukan rekomendasi atau probabilitas.'}}
