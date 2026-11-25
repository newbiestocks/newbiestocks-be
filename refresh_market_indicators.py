"""Bangun ulang snapshot indikator semua simbol/sumber setelah migrasi."""
from sqlalchemy import text
from app.db.connection import get_engine
from app.modules.market.repository import refresh_indicator_snapshot

with get_engine().begin() as connection:
    pairs = connection.execute(text("SELECT DISTINCT symbol,source FROM market_close ORDER BY source,symbol")).all()
    refreshed = sum(1 for symbol, source in pairs if refresh_indicator_snapshot(connection, symbol, source))
print(f"{refreshed} snapshot indikator dibuat atau diperbarui dari {len(pairs)} pasangan simbol/sumber.")
