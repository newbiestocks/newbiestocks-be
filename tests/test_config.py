"""Pengujian guard konfigurasi tanpa menghubungi database."""
import pytest  # Menyediakan pemeriksaan exception dan parameterisasi.
from pydantic import ValidationError  # Error validasi konfigurasi.
from app.core.config import Settings  # Konfigurasi yang diuji.

def make_settings(**overrides):
    values = dict(app_env="test", app_secret_key="x" * 32, database_url="postgresql+psycopg://user:pass@localhost/newbiestock_test", cors_origins="http://localhost:5173", session_cookie_secure=False)  # Nilai contoh lokal.
    values.update(overrides)  # Setiap test dapat mengganti satu nilai.
    return Settings(_env_file=None, **values)  # Jangan baca file pengguna.

def test_test_database_is_accepted():
    assert make_settings().app_env == "test"  # Nama database test valid.

@pytest.mark.parametrize("changes", [{"database_url": "postgresql+psycopg://u:p@localhost/newbiestock_dev"}, {"app_secret_key": "short"}, {"cors_origins": "*"}, {"app_env": "production", "database_url": "postgresql+psycopg://u:p@localhost/newbiestock_prod"}])
def test_unsafe_config_is_rejected(changes):
    with pytest.raises(ValidationError):  # Konfigurasi yang tidak aman harus gagal.
        make_settings(**changes)

def test_single_file_environment_selection(tmp_path, monkeypatch):
    from app.core import config
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.delenv("APP_ENV", raising=False)
    for prefix in ('DEVELOPMENT_', 'TEST_'):
        for key in ('APP_SECRET_KEY','DATABASE_URL','CORS_ORIGINS','SESSION_COOKIE_SECURE','SESSION_COOKIE_SAMESITE','LOG_LEVEL','TZ'):
            monkeypatch.delenv(prefix + key, raising=False)
    (tmp_path / ".env").write_text("APP_ENV=test\nTEST_APP_SECRET_KEY=" + "x" * 32 + "\nTEST_DATABASE_URL=postgresql+psycopg://u:p@localhost/example_test\nTEST_CORS_ORIGINS=http://localhost:5173\nTEST_SESSION_COOKIE_SECURE=false\nDEVELOPMENT_APP_SECRET_KEY=" + "y" * 32 + "\nDEVELOPMENT_DATABASE_URL=postgresql+psycopg://u:p@localhost/example_dev\nDEVELOPMENT_CORS_ORIGINS=http://localhost:5173\nDEVELOPMENT_SESSION_COOKIE_SECURE=false\n", encoding="utf-8")
    config.get_settings.cache_clear()
    try:
        assert config.get_settings().app_env == "test"
        monkeypatch.setenv("APP_ENV", "development")
        config.get_settings.cache_clear()
        assert config.get_settings().database_url.endswith("example_dev")
    finally:
        config.get_settings.cache_clear()

