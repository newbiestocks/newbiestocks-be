"""Filter screener historis dari snapshot indikator yang tersimpan."""
import re
from decimal import Decimal
from typing import Literal
from fastapi import APIRouter, Cookie, Request
from pydantic import BaseModel, Field, field_validator, model_validator
from app.modules.auth.route import check_origin
from . import repository, service

router = APIRouter(prefix="/api/v1/screener", tags=["screener"])


class CustomFilters(BaseModel):
    min_rsi: Decimal | None = Field(default=None, ge=0, le=100, max_digits=8, decimal_places=4)
    max_rsi: Decimal | None = Field(default=None, ge=0, le=100, max_digits=8, decimal_places=4)
    close_above_sma20: bool = False
    sma20_above_sma50: bool = False
    macd_bullish: bool = False
    breakout_20: bool = False
    min_volume_ratio: Decimal | None = Field(default=None, ge=0, le=100, max_digits=8, decimal_places=4)

    @model_validator(mode="after")
    def validate_filters(self):
        if self.min_rsi is not None and self.max_rsi is not None and self.min_rsi > self.max_rsi:
            raise ValueError("RSI minimum melebihi maksimum")
        if not any((self.min_rsi is not None, self.max_rsi is not None, self.close_above_sma20,
                    self.sma20_above_sma50, self.macd_bullish, self.breakout_20,
                    self.min_volume_ratio is not None)):
            raise ValueError("Pilih minimal satu kriteria custom")
        return self


class ScreenerInput(BaseModel):
    source: str = Field(min_length=1, max_length=100)
    strategy: Literal["trend_following", "momentum", "breakout", "volume_spike", "custom"] = "trend_following"
    custom: CustomFilters | None = None
    after: str = Field(default="", max_length=16)

    @field_validator("source")
    @classmethod
    def clean_source(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Sumber wajib diisi")
        return value

    @field_validator("after")
    @classmethod
    def clean_after(cls, value):
        value = value.strip().upper()
        if value and not re.fullmatch(r"[A-Z0-9.^-]{1,16}", value):
            raise ValueError("Cursor tidak valid")
        return value

    @model_validator(mode="after")
    def validate_custom(self):
        if self.strategy == "custom" and self.custom is None:
            raise ValueError("Filter custom wajib diisi")
        if self.strategy != "custom" and self.custom is not None:
            raise ValueError("Filter custom hanya berlaku untuk strategi custom")
        return self


def _number(row, key):
    value = row.get(key)
    return Decimal(value) if value is not None else None


def _matches(row, payload):
    close = _number(row, "close_price")
    sma20 = _number(row, "sma_20")
    sma50 = _number(row, "sma_50")
    rsi = _number(row, "rsi_14")
    macd_line = _number(row, "macd_line")
    macd_signal = _number(row, "macd_signal")
    breakout = _number(row, "previous_20_high")
    volume_ratio = _number(row, "volume_ratio_20")

    if payload.strategy == "trend_following":
        return all(v is not None for v in (close, sma20, sma50, macd_line, macd_signal)) and close > sma20 and sma20 > sma50 and macd_line > macd_signal
    if payload.strategy == "momentum":
        histogram = _number(row, "macd_histogram")
        return rsi is not None and Decimal("50") <= rsi <= Decimal("70") and histogram is not None and histogram > 0
    if payload.strategy == "breakout":
        return close is not None and breakout is not None and close > breakout
    if payload.strategy == "volume_spike":
        return volume_ratio is not None and volume_ratio >= Decimal("2")

    filters = payload.custom
    if filters.min_rsi is not None and (rsi is None or rsi < filters.min_rsi):
        return False
    if filters.max_rsi is not None and (rsi is None or rsi > filters.max_rsi):
        return False
    if filters.close_above_sma20 and (close is None or sma20 is None or close <= sma20):
        return False
    if filters.sma20_above_sma50 and (sma20 is None or sma50 is None or sma20 <= sma50):
        return False
    if filters.macd_bullish and (macd_line is None or macd_signal is None or macd_line <= macd_signal):
        return False
    if filters.breakout_20 and (close is None or breakout is None or close <= breakout):
        return False
    if filters.min_volume_ratio is not None and (volume_ratio is None or volume_ratio < filters.min_volume_ratio):
        return False
    return True


@router.post("/run")
def run_screener(payload: ScreenerInput, request: Request, newbiestock_session: str | None = Cookie(default=None)):
    check_origin(request)
    service.authorize(newbiestock_session)
    groups, more = repository.screener_rows(payload.source, payload.after)
    result = []
    for row in groups:
        if _matches(row, payload):
            result.append({
                "symbol": row["symbol"], "source": row["source"], "market_date": row["market_date"],
                "close_price": str(row["close_price"]), "rsi_14": str(row["rsi_14"]) if row["rsi_14"] is not None else None,
                "sma_20": str(row["sma_20"]) if row["sma_20"] is not None else None,
                "sma_50": str(row["sma_50"]) if row["sma_50"] is not None else None,
                "macd_histogram": str(row["macd_histogram"]) if row["macd_histogram"] is not None else None,
                "previous_20_high": str(row["previous_20_high"]) if row["previous_20_high"] is not None else None,
                "volume_ratio_20": str(row["volume_ratio_20"]) if row["volume_ratio_20"] is not None else None,
                "source_timestamp": row["source_timestamp"], "fetched_at": row["fetched_at"],
                "data_status": "historical",
            })
    return {"data": result, "meta": {
        "processed": len(groups), "matched": len(result),
        "next_cursor": groups[-1]["symbol"] if more and groups else None,
        "strategy": payload.strategy,
        "description": "Filter berdasarkan snapshot indikator tersimpan; bukan sinyal, probabilitas, atau rekomendasi.",
    }}
