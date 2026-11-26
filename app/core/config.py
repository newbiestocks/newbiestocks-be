"""Memilih dan memvalidasi konfigurasi untuk satu environment."""
import os  # Membaca environment yang dipilih saat proses dimulai.
from functools import lru_cache  # Menyimpan konfigurasi yang telah divalidasi.
from pathlib import Path  # Membentuk lokasi file secara aman.
from typing import Literal  # Membatasi nilai yang diterima.
from urllib.parse import urlsplit  # Memeriksa nama database dari URL.

from dotenv import dotenv_values  # Membaca satu file tanpa mengubah environment proses.
from pydantic import Field, field_validator, model_validator  # Validasi konfigurasi.
from pydantic_settings import BaseSettings, SettingsConfigDict  # Membaca environment dan file .env.

ROOT = Path(__file__).resolve().parents[2]  # Folder backend, terlepas dari direktori kerja.

class Settings(BaseSettings):
    """Pengaturan wajib; rahasia hanya tersedia di backend."""
    model_config = SettingsConfigDict(extra="ignore")  # Abaikan variabel lain dalam file.
    app_env: Literal["development", "test", "production"]  # Identitas environment.
    app_secret_key: str  # Cadangan kunci untuk fitur autentikasi mendatang.
    database_url: str  # URL PostgreSQL khusus environment ini.
    cors_origins: str  # Daftar origin frontend, dipisahkan koma.
    session_cookie_secure: bool = True  # Wajib aman ketika production.
    session_cookie_samesite: Literal["lax", "strict"] = "lax"  # Kebijakan cookie.
    log_level: str = "INFO"  # Tingkat log aplikasi.
    tz: str = "Asia/Jakarta"  # Zona waktu tampilan.
    idx_api_base_url: str = "https://use.api.co.id"  # Gateway Api.co.id.
    idx_api_key: str | None = None  # Rahasia provider, hanya di backend.
    api_co_id_monthly_hit_limit: int = Field(default=500, ge=1, le=1000000)  # Batas lokal hit bulanan.

    @field_validator("app_secret_key")
    @classmethod
    def secret_is_long(cls, value: str) -> str:
        if len(value) < 32:  # Kunci pendek ditolak sebelum aplikasi berjalan.
            raise ValueError("APP_SECRET_KEY minimal 32 karakter")
        return value

    @model_validator(mode="after")
    def validate_environment(self):
        url = urlsplit(self.database_url)  # Pisahkan komponen URL tanpa mencetak credential.
        if url.scheme != "postgresql+psycopg" or not url.hostname or not url.path.strip("/"):
            raise ValueError("DATABASE_URL harus berupa URL postgresql+psycopg dengan nama database")
        name = url.path.strip("/").lower()  # Nama database digunakan untuk guard test.
        if self.app_env == "test" and not name.endswith("_test"):
            raise ValueError("Database test harus terpisah dan berakhiran _test")
        if self.app_env != "test" and name.endswith("_test"):
            raise ValueError("Database _test hanya untuk environment test")
        origins = [item.strip() for item in self.cors_origins.split(",") if item.strip()]
        if not origins or any(not item.startswith(("http://", "https://")) or "*" in item for item in origins):
            raise ValueError("CORS_ORIGINS harus berisi origin HTTP eksplisit")
        if self.app_env == "production" and (not self.session_cookie_secure or any(not o.startswith("https://") for o in origins)):
            raise ValueError("Production memerlukan cookie aman dan origin HTTPS")
        return self

@lru_cache
def get_settings() -> Settings:
    # Variabel proses memiliki prioritas atas isi file, termasuk pilihan APP_ENV.
    values = dotenv_values(ROOT / ".env", encoding="utf-8")
    selected = os.environ.get("APP_ENV", values.get("APP_ENV") or "development").lower()
    if selected not in {"development", "test", "production"}:
        raise ValueError("APP_ENV tidak dikenal")
    prefix = selected.upper() + "_"  # Ambil hanya konfigurasi milik environment aktif.
    names = ("APP_SECRET_KEY", "DATABASE_URL", "CORS_ORIGINS", "SESSION_COOKIE_SECURE", "SESSION_COOKIE_SAMESITE", "LOG_LEVEL", "TZ", "IDX_API_BASE_URL", "IDX_API_KEY", "API_CO_ID_MONTHLY_HIT_LIMIT")
    settings = {"app_env": selected}
    for name in names:
        key = prefix + name
        value = os.environ.get(key, values.get(key))
        if value is not None:
            settings[name.lower()] = value
    return Settings(_env_file=None, **settings)  # Validasi hanya environment aktif.
