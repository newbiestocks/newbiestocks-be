"""Validasi input portofolio dan transaksi manual."""
from decimal import Decimal
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, Field, field_validator, model_validator

class PortfolioInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    opening_cash: Decimal = Field(ge=0, max_digits=24, decimal_places=2)
    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        value = value.strip()
        if not value: raise ValueError("Nama wajib diisi")
        return value

class TradeInput(BaseModel):
    request_id: UUID
    symbol: str = Field(min_length=1, max_length=12, pattern=r"^[A-Z0-9]{1,12}$")
    side: Literal["BUY", "SELL"]
    quantity: int = Field(gt=0, le=1000000000, strict=True)
    price: Decimal = Field(gt=0, max_digits=20, decimal_places=2)
    fee: Decimal = Field(ge=0, max_digits=24, decimal_places=2)
    @field_validator("symbol", mode="before")
    @classmethod
    def clean_symbol(cls, value):
        return value.strip().upper() if isinstance(value, str) else value

class CashInput(BaseModel):
    request_id: UUID
    direction: Literal["DEPOSIT", "WITHDRAW", "DIVIDEND"]
    amount: Decimal = Field(gt=0, max_digits=24, decimal_places=2)
    note: str = Field(default="", max_length=200)

    @field_validator("note")
    @classmethod
    def clean_note(cls, value):
        return value.strip()

    @model_validator(mode="after")
    def require_dividend_evidence_note(self):
        if self.direction == "DIVIDEND" and len(self.note) < 3:
            raise ValueError("Catatan dividen wajib memuat referensi bukti pembayaran")
        return self


class ReversalInput(BaseModel):
    """Permintaan pembatalan. request_id menjamin pengulangan (retry) tidak membuat pembalik ganda."""
    request_id: UUID
    reason: str = Field(min_length=3, max_length=200)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value = value.strip()
        if len(value) < 3: raise ValueError("Alasan pembatalan wajib diisi")
        return value


class JournalInput(BaseModel):
    """Catatan evaluasi pribadi untuk satu transaksi ledger."""
    thesis: str = Field(default="", max_length=2000)
    setup: str = Field(default="", max_length=120)
    execution_notes: str = Field(default="", max_length=2000)
    emotion: str = Field(default="", max_length=120)
    lesson: str = Field(default="", max_length=2000)
    tags: list[str] = Field(default_factory=list, max_length=10)

    @field_validator("thesis", "setup", "execution_notes", "emotion", "lesson")
    @classmethod
    def trim_journal_text(cls, value):
        return value.strip()

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, values):
        cleaned = []
        for value in values:
            tag = value.strip().lower()
            if not tag:
                continue
            if len(tag) > 30:
                raise ValueError("Setiap tag maksimal 30 karakter")
            if tag not in cleaned:
                cleaned.append(tag)
        if len(cleaned) > 10:
            raise ValueError("Maksimal 10 tag per transaksi")
        return cleaned
