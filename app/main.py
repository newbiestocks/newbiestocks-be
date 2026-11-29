"""API fondasi newbiestocks."""

import asyncio
from contextlib import asynccontextmanager, suppress  # Mengatur lifecycle aplikasi.
from fastapi import FastAPI, HTTPException  # API dan respons kesalahan.
from fastapi.middleware.cors import CORSMiddleware  # Membatasi origin browser.
from sqlalchemy import text  # Query pemeriksaan koneksi sederhana.
from sqlalchemy.exc import (
    SQLAlchemyError,
)  # Menangani kegagalan database tanpa membocorkan detail.
from app.core.config import get_settings  # Validasi konfigurasi.
from app.db.connection import get_engine  # Koneksi database.
from app.core.activity_audit import ActivityAuditMiddleware
from app.core.audit_retention import audit_retention_loop
from app.modules.auth.route import router as auth_router
from app.modules.favorites.route import router as favorites_router
from app.modules.market.route import router as market_router, stocks_router
from app.modules.market.bei_eod_route import router as bei_eod_router
from app.modules.market.screener import router as screener_router
from app.modules.market.intelligence_route import router as market_intelligence_router
from app.modules.portfolio.route import router as portfolio_router
from app.modules.notification.route import (
    router as notification_router,
    settings_router as notification_settings_router,
)
from app.modules.notification.socket import router as notification_socket_router
from app.modules.risk.route import router as risk_router
from app.modules.paper.route import router as paper_router
from app.modules.news.route import router as news_router
from app.modules.admin.route import router as admin_router
from app.modules.backtest.route import router as backtest_router
from app.modules.calendar.route import router as calendar_router
from app.modules.models.route import router as models_router
from app.modules.system.route import router as system_router
from app.modules.settings.route import router as settings_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()  # Konfigurasi tidak valid menggagalkan startup.
    task = asyncio.create_task(audit_retention_loop()) if settings.app_env != 'test' else None
    try:
        yield  # Jalankan aplikasi setelah konfigurasi lolos.
    finally:
        if task is not None:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task


settings = get_settings()  # Validasi sebelum middleware dipasang.
app = FastAPI(
    title="newbiestocks", lifespan=lifespan
)  # Dokumentasi otomatis tersedia di /docs.
app.add_middleware(ActivityAuditMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_methods=["GET", "POST", "DELETE", "PATCH", "PUT"],
    allow_headers=["Content-Type"],
    allow_credentials=True,
)  # Hanya izinkan origin yang dikonfigurasi.

app.include_router(settings_router)
app.include_router(system_router)
app.include_router(models_router)
app.include_router(calendar_router)
app.include_router(backtest_router)
app.include_router(admin_router)
app.include_router(news_router)
app.include_router(paper_router)
app.include_router(risk_router)
app.include_router(notification_socket_router)
app.include_router(notification_settings_router)
app.include_router(notification_router)
app.include_router(portfolio_router)
app.include_router(market_intelligence_router)
app.include_router(screener_router)
app.include_router(stocks_router)
app.include_router(market_router)
app.include_router(bei_eod_router)
app.include_router(favorites_router)
app.include_router(auth_router)  # Daftarkan endpoint sesi.


@app.get("/api/v1/health")
def health():
    return {
        "data": {"status": "ok", "app": "newbiestocks"}
    }  # Liveness tidak bergantung database.


@app.get("/api/v1/ready")
def ready():
    try:
        with get_engine().connect() as connection:  # Buka koneksi hanya saat diperlukan.
            connection.execute(text("SELECT 1"))  # Pastikan database menjawab.
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503, detail="Database belum siap"
        ) from None  # Jangan bocorkan URL database.
    return {"data": {"status": "ready"}}  # Database dapat diakses.
