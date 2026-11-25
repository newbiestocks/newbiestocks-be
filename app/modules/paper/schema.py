"""Validasi akun dan order simulasi."""
from decimal import Decimal
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, Field, field_validator, model_validator

class PaperAccountInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    initial_cash: Decimal = Field(gt=0, max_digits=24, decimal_places=2)
    buy_fee: Decimal = Field(default=Decimal('0.0015'), ge=0, lt=1, max_digits=8, decimal_places=6)
    sell_fee: Decimal = Field(default=Decimal('0.0025'), ge=0, lt=1, max_digits=8, decimal_places=6)
    slippage: Decimal = Field(default=Decimal('0.001'), ge=0, lt=1, max_digits=8, decimal_places=6)
    risk_fraction: Decimal = Field(default=Decimal('0.01'), gt=0, le=1, max_digits=8, decimal_places=6)
    max_portfolio_risk: Decimal = Field(default=Decimal('0.02'), gt=0, le=1, max_digits=8, decimal_places=6)
    max_allocation: Decimal = Field(default=Decimal('0.20'), gt=0, le=1, max_digits=8, decimal_places=6)
    lot_size: int = Field(default=100, ge=1, le=1000000, strict=True)
    max_positions: int = Field(default=5, ge=1, le=100, strict=True)
    @field_validator('name')
    @classmethod
    def clean_name(cls, value):
        value = value.strip()
        if not value: raise ValueError('Nama wajib diisi')
        return value

class PaperOrderInput(BaseModel):
    request_id: UUID
    symbol: str = Field(min_length=1, max_length=12, pattern=r'^[A-Z0-9]{1,12}$')
    side: Literal['BUY', 'SELL']
    quantity: int = Field(gt=0, le=1000000000, strict=True)
    reference_price: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    stop_price: Decimal | None = Field(default=None, gt=0, max_digits=18, decimal_places=2)
    liquid_shares: int | None = Field(default=None, ge=0, le=1000000000000, strict=True)
    @field_validator('symbol', mode='before')
    @classmethod
    def clean_symbol(cls, value):
        return value.strip().upper() if isinstance(value, str) else value
    @model_validator(mode='after')
    def validate_buy(self):
        if self.side == 'BUY' and (self.stop_price is None or self.stop_price >= self.reference_price or self.liquid_shares is None):
            raise ValueError('Pembelian membutuhkan stop di bawah harga referensi dan batas likuiditas')
        if self.side == 'SELL' and (self.stop_price is not None or self.liquid_shares is None):
            raise ValueError('Penjualan memerlukan batas likuiditas dan tidak menggunakan stop')
        return self
