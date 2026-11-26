"""Persistent monthly request accounting for the Api.co.id free-tier budget."""
from datetime import date
from zoneinfo import ZoneInfo

from sqlalchemy import text

from app.core.config import get_settings
from app.db.connection import get_engine

WIB = ZoneInfo("Asia/Jakarta")
PROVIDER = "api.co.id"


class ApiCoIdQuotaExceeded(RuntimeError):
    """The local monthly request budget has been exhausted or cannot be enforced."""


def current_usage_month(today=None):
    today = today or date.today()
    return today.replace(day=1)


def reserve_api_co_id_hit(today=None):
    """Atomically reserve one provider hit before sending an outbound request.

    A reservation is intentionally counted even if the network/provider later fails:
    the client cannot reliably know whether the provider counted that request.
    """
    settings = get_settings()
    limit = settings.api_co_id_monthly_hit_limit
    month = current_usage_month(today or __import__("datetime").datetime.now(WIB).date())
    statement = text("""
        INSERT INTO provider_api_usage (provider, usage_month, hit_count, hit_limit, updated_at)
        VALUES (:provider, :usage_month, 1, :hit_limit, now())
        ON CONFLICT (provider, usage_month) DO UPDATE
        SET hit_count = provider_api_usage.hit_count + 1,
            hit_limit = EXCLUDED.hit_limit,
            updated_at = now()
        WHERE provider_api_usage.hit_count < EXCLUDED.hit_limit
        RETURNING hit_count, hit_limit
    """)
    try:
        with get_engine().begin() as connection:
            row = connection.execute(statement, {
                "provider": PROVIDER,
                "usage_month": month,
                "hit_limit": limit,
            }).mappings().first()
            if row is None:
                current = connection.execute(text("""
                    SELECT hit_count, hit_limit
                    FROM provider_api_usage
                    WHERE provider=:provider AND usage_month=:usage_month
                """), {"provider": PROVIDER, "usage_month": month}).mappings().first()
                used = current["hit_count"] if current else limit
                raise ApiCoIdQuotaExceeded(
                    f"Kuota lokal Api.co.id bulan {month:%Y-%m} habis "
                    f"({used}/{limit} hit). Request dihentikan sebelum dikirim."
                )
            return {
                "provider": PROVIDER,
                "usage_month": month.isoformat(),
                "used": row["hit_count"],
                "limit": row["hit_limit"],
                "remaining": max(0, row["hit_limit"] - row["hit_count"]),
            }
    except ApiCoIdQuotaExceeded:
        raise
    except Exception as exc:
        raise ApiCoIdQuotaExceeded(
            "Meter kuota Api.co.id tidak dapat diakses. Request dihentikan "
            "untuk mencegah pemakaian API tanpa pencatatan. Pastikan migrasi "
            "provider_api_usage sudah diterapkan."
        ) from exc


def get_api_co_id_usage(today=None):
    """Read the current month's local usage without making a provider request."""
    settings = get_settings()
    month = current_usage_month(today or __import__("datetime").datetime.now(WIB).date())
    try:
        with get_engine().connect() as connection:
            row = connection.execute(text("""
                SELECT hit_count, hit_limit, updated_at
                FROM provider_api_usage
                WHERE provider=:provider AND usage_month=:usage_month
            """), {"provider": PROVIDER, "usage_month": month}).mappings().first()
    except Exception as exc:
        raise ApiCoIdQuotaExceeded(
            "Status kuota belum tersedia. Pastikan migrasi provider_api_usage sudah diterapkan."
        ) from exc
    used = int(row["hit_count"]) if row else 0
    limit = int(row["hit_limit"]) if row else settings.api_co_id_monthly_hit_limit
    return {
        "provider": PROVIDER,
        "usage_month": month.isoformat(),
        "used": used,
        "limit": limit,
        "remaining": max(0, limit - used),
        "updated_at": row["updated_at"] if row else None,
        "enforcement": "local_request_reservations",
        "provider_reported_usage": False,
    }
