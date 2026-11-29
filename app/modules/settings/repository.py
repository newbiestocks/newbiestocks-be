"""Baca dan ubah pengaturan hanya untuk pemilik sesi."""
from sqlalchemy import text
from app.db.connection import get_engine

_DEFAULT_PROVIDER_PREFERENCES = {
    "primary_provider": "bei.public.eod",
    "api_co_id_enabled": False,
    "api_co_id_mode": "candidate",
    "api_co_id_verify": False,
    "api_co_id_auto": False,
    "api_co_id_max_candidates": 20,
}


def get_theme(uid):
    with get_engine().connect() as connection:
        return connection.execute(
            text("SELECT theme FROM user_setting WHERE user_id=:uid"),
            {"uid": uid},
        ).scalar_one_or_none()


def get_settings(uid):
    with get_engine().connect() as connection:
        row = connection.execute(
            text("""SELECT u.theme, p.price_source, p.fundamental_source
                FROM mst_user account
                LEFT JOIN user_setting u ON u.user_id=account.id
                LEFT JOIN user_source_preference p ON p.user_id=account.id
                WHERE account.id=:uid"""),
            {"uid": uid},
        ).mappings().first()
        result = dict(row) if row else {
            "theme": None, "price_source": None, "fundamental_source": None,
        }
        for key, value in _DEFAULT_PROVIDER_PREFERENCES.items():
            if result.get(key) is None:
                result[key] = value
        return result


def set_theme(uid, theme):
    with get_engine().begin() as connection:
        connection.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"),
            {"key": f"user-setting:{uid}"},
        )
        previous = connection.execute(
            text("SELECT theme FROM user_setting WHERE user_id=:uid"),
            {"uid": uid},
        ).scalar_one_or_none()
        connection.execute(
            text("""INSERT INTO user_setting(user_id,theme) VALUES (:uid,:theme)
                ON CONFLICT(user_id) DO UPDATE
                SET theme=EXCLUDED.theme,updated_at=now()"""),
            {"uid": uid, "theme": theme},
        )
        if previous != theme:
            connection.execute(
                text("""INSERT INTO user_setting_audit(user_id,before_theme,after_theme)
                    VALUES (:uid,:before,:after)"""),
                {"uid": uid, "before": previous, "after": theme},
            )
        return theme


def set_source_preferences(uid, price_source, fundamental_source):
    with get_engine().begin() as connection:
        connection.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"),
            {"key": f"user-setting:{uid}"},
        )
        connection.execute(
            text("""INSERT INTO user_source_preference(user_id,price_source,fundamental_source)
                VALUES (:uid,:price_source,:fundamental_source)
                ON CONFLICT(user_id) DO UPDATE SET
                    price_source=EXCLUDED.price_source,
                    fundamental_source=EXCLUDED.fundamental_source,
                    updated_at=now()"""),
            {
                "uid": uid,
                "price_source": price_source,
                "fundamental_source": fundamental_source,
            },
        )
        return {
            "price_source": price_source,
            "fundamental_source": fundamental_source,
        }


def set_market_provider_preferences(uid, changes):
    """Compatibility response: removed provider switches cannot be enabled."""
    if any(changes.get(key) for key in ("api_co_id_enabled", "api_co_id_verify", "api_co_id_auto")):
        raise ValueError("API.co.id sudah dihapus dari pilihan sumber")
    return dict(_DEFAULT_PROVIDER_PREFERENCES)
