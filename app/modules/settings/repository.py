"""Baca dan ubah pengaturan hanya untuk pemilik sesi."""
from sqlalchemy import text
from app.db.connection import get_engine

def get_theme(uid):
    with get_engine().connect() as connection:
        return connection.execute(text('SELECT theme FROM user_setting WHERE user_id=:uid'), {'uid':uid}).scalar_one_or_none()

def set_theme(uid, theme):
    with get_engine().begin() as connection:
        # Serialisasi perubahan akun untuk audit before/after yang konsisten.
        connection.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"), {'key':f'user-setting:{uid}'})
        previous = connection.execute(text('SELECT theme FROM user_setting WHERE user_id=:uid'), {'uid':uid}).scalar_one_or_none()
        connection.execute(text('INSERT INTO user_setting(user_id,theme) VALUES (:uid,:theme) ON CONFLICT(user_id) DO UPDATE SET theme=EXCLUDED.theme,updated_at=now()'), {'uid':uid,'theme':theme})
        if previous != theme:
            connection.execute(text('INSERT INTO user_setting_audit(user_id,before_theme,after_theme) VALUES (:uid,:before,:after)'), {'uid':uid,'before':previous,'after':theme})
        return theme
