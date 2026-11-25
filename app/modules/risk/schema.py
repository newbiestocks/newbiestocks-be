"""Batas masukan untuk simulasi ukuran posisi."""
from decimal import Decimal
from pydantic import BaseModel, Field, model_validator

class PositionSizeInput(BaseModel):
    equity: Decimal = Field(gt=0, max_digits=20, decimal_places=2)
    cash: Decimal = Field(ge=0, max_digits=20, decimal_places=2)
    entry: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    stop: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    risk_fraction: Decimal = Field(gt=0, le=1, max_digits=8, decimal_places=6)
    max_allocation_fraction: Decimal = Field(gt=0, le=1, max_digits=8, decimal_places=6)
    buy_fee_fraction: Decimal = Field(ge=0, lt=1, max_digits=8, decimal_places=6)
    sell_fee_fraction: Decimal = Field(ge=0, lt=1, max_digits=8, decimal_places=6)
    slippage_fraction: Decimal = Field(ge=0, lt=1, max_digits=8, decimal_places=6)
    lot_size: int = Field(gt=0, le=1000000, strict=True)
    max_liquid_shares: int = Field(ge=0, le=1000000000000, strict=True)

    @model_validator(mode='after')
    def validate_stop(self):
        if self.stop >= self.entry: raise ValueError('Stop loss harus lebih rendah dari harga masuk')
        return self
