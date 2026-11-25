"""Aturan input kode saham untuk daftar pantauan."""
from pydantic import BaseModel, Field, field_validator

class FavoriteInput(BaseModel):
    symbol: str = Field(min_length=1, max_length=12, pattern=r"^[A-Z0-9]{1,12}$")

    @field_validator("symbol", mode="before")
    @classmethod
    def normalize_symbol(cls, value):
        return value.strip().upper() if isinstance(value, str) else value
