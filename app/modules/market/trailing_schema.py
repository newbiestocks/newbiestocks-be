from decimal import Decimal
from pydantic import BaseModel, Field


class TrailingInput(BaseModel):
    source: str = Field(default='bei.public.eod', min_length=1, max_length=100)
    peak_price: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
