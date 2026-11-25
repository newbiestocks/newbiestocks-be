"""Validasi parameter backtest yang dibatasi untuk resource lokal."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, Field, field_validator, model_validator

class BacktestInput(BaseModel):
    request_id: UUID
    symbol: str = Field(min_length=1, max_length=16, pattern=r'^[A-Z0-9.^-]{1,16}$')
    source: str = Field(min_length=1, max_length=100)
    strategy: Literal['sma_5_20', 'ema_9_21', 'rsi_14_reversion'] = 'sma_5_20'
    start: date
    end: date
    initial_cash: Decimal = Field(gt=0, max_digits=20, decimal_places=2)
    buy_fee_fraction: Decimal = Field(ge=0, lt=1, max_digits=8, decimal_places=6)
    sell_fee_fraction: Decimal = Field(ge=0, lt=1, max_digits=8, decimal_places=6)
    slippage_fraction: Decimal = Field(ge=0, lt=1, max_digits=8, decimal_places=6)
    risk_fraction: Decimal = Field(gt=0, le=1, max_digits=8, decimal_places=6)
    max_allocation_fraction: Decimal = Field(gt=0, le=1, max_digits=8, decimal_places=6)
    stop_fraction: Decimal = Field(gt=0, lt=1, max_digits=8, decimal_places=6)
    lot_size: int = Field(gt=0, le=1000000, strict=True)
    max_liquid_shares: int = Field(ge=0, le=1000000000000, strict=True)
    @field_validator('symbol', mode='before')
    @classmethod
    def normalize_symbol(cls, value): return value.strip().upper() if isinstance(value, str) else value
    @field_validator('source')
    @classmethod
    def normalize_source(cls, value):
        value = value.strip()
        if not value: raise ValueError('Sumber wajib diisi')
        return value
    @model_validator(mode='after')
    def validate_period(self):
        if self.start < date(1900, 1, 1) or self.start > self.end or self.end > datetime.now(timezone(timedelta(hours=7))).date() or (self.end - self.start).days > 730: raise ValueError('Periode harus historis dan tidak melebihi 730 hari')
        return self
