"""Seluruh query notifikasi dibatasi identitas pengguna."""
from sqlalchemy import text
from app.db.connection import get_engine

def list_items(user_id, limit, offset):
    with get_engine().connect() as conn:
        rows = conn.execute(text("SELECT id, kind, message, read_at, created_at FROM notification WHERE user_id=:uid ORDER BY id DESC LIMIT :limit OFFSET :offset"), {"uid": user_id, "limit": limit, "offset": offset}).mappings().all()
        unread = conn.execute(text("SELECT count(*) FROM notification WHERE user_id=:uid AND read_at IS NULL"), {"uid": user_id}).scalar_one()
        return [dict(row) for row in rows], unread

def mark_read(user_id, notification_id):
    with get_engine().begin() as conn:
        row = conn.execute(text("UPDATE notification SET read_at=COALESCE(read_at, now()) WHERE user_id=:uid AND id=:id RETURNING id"), {"uid": user_id, "id": notification_id}).first()
        return row is not None


def get_setting(user_id):
    with get_engine().connect() as conn:
        value = conn.execute(text('SELECT in_app_enabled FROM notification_setting WHERE user_id=:uid'), {'uid':user_id}).scalar_one_or_none()
        return bool(value) if value is not None else False  # Tidak ada konfigurasi berarti belum opt-in.

def set_setting(user_id, enabled):
    with get_engine().begin() as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"), {'key':f'notification-setting:{user_id}'})
        old = conn.execute(text('SELECT in_app_enabled FROM notification_setting WHERE user_id=:uid'), {'uid':user_id}).scalar_one_or_none()
        before = bool(old) if old is not None else False
        conn.execute(text('INSERT INTO notification_setting(user_id,in_app_enabled) VALUES (:uid,:enabled) ON CONFLICT(user_id) DO UPDATE SET in_app_enabled=EXCLUDED.in_app_enabled,updated_at=now()'), {'uid':user_id,'enabled':enabled})
        if before != enabled:
            conn.execute(text('INSERT INTO notification_setting_audit(user_id,before_enabled,after_enabled) VALUES (:uid,:before,:after)'), {'uid':user_id,'before':before,'after':enabled})
        return enabled


def mark_all_read(user_id):
    """Tandai hanya notifikasi yang dimiliki pengguna aktif."""
    with get_engine().begin() as conn:
        result = conn.execute(text('UPDATE notification SET read_at=now() WHERE user_id=:uid AND read_at IS NULL'), {'uid':user_id})
        return result.rowcount
