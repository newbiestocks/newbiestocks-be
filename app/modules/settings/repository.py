"""Baca dan ubah pengaturan hanya untuk pemilik sesi."""
from sqlalchemy import text
from app.db.connection import get_engine


def get_theme(uid):
    with get_engine().connect() as connection:
        return connection.execute(
            text("SELECT theme FROM user_setting WHERE user_id=:uid"),
            {"uid": uid},
        ).scalar_one_or_none()


def get_settings(uid):
    with get_engine().connect() as connection:
        row = connection.execute(
            text("""SELECT theme, price_source, fundamental_source
                FROM user_setting u
                LEFT JOIN user_source_preference p USING (user_id)
                WHERE u.user_id=:uid"""),
            {"uid": uid},
        ).mappings().first()
        if not row:
            preference = connection.execute(
                text("""SELECT price_source, fundamental_source
                    FROM user_source_preference WHERE user_id=:uid"""),
                {"uid": uid},
            ).mappings().first()
            return {
                "theme": None,
                "price_source": preference["price_source"] if preference else None,
                "fundamental_source": preference["fundamental_source"] if preference else None,
            }
        return dict(row)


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
