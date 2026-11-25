"""Pembuatan koneksi database tanpa membuka koneksi saat import."""
from functools import lru_cache  # Engine dipakai ulang dalam satu proses.
from sqlalchemy import create_engine  # Membuat pool koneksi PostgreSQL.
from app.core.config import get_settings  # Mengambil konfigurasi tervalidasi.

@lru_cache
def get_engine():
    return create_engine(get_settings().database_url, pool_pre_ping=True, connect_args={"connect_timeout": 3})  # Periksa koneksi sebelum dipakai.
