"""Akses tabel akun dan sesi; transaksi ditangani di sini."""
from sqlalchemy import text
from app.db.connection import get_engine

def get_attempt_count(client_hash, cutoff):
    """Baca jumlah kegagalan pada jendela 15 menit tanpa menambah hitungan."""
    with get_engine().connect() as connection:
        return connection.execute(text("SELECT attempts FROM auth_attempt WHERE client_hash=:client AND window_start>=:cutoff"), {"client": client_hash, "cutoff": cutoff}).scalar_one_or_none() or 0


def record_attempt(client_hash, now, cutoff):
    """Tambah satu kegagalan secara atomik; aman untuk beberapa worker."""
    with get_engine().begin() as connection:
        return connection.execute(text("""INSERT INTO auth_attempt(client_hash, attempts, window_start) VALUES (:client, 1, :now) ON CONFLICT (client_hash) DO UPDATE SET attempts = CASE WHEN auth_attempt.window_start < :cutoff THEN 1 ELSE auth_attempt.attempts + 1 END, window_start = CASE WHEN auth_attempt.window_start < :cutoff THEN :now ELSE auth_attempt.window_start END RETURNING attempts"""), {"client": client_hash, "now": now, "cutoff": cutoff}).scalar_one()

def create_user(email, password_hash):
    with get_engine().begin() as connection:
        user_id = connection.execute(text("INSERT INTO mst_user(email, password_hash) VALUES (:email, :password) RETURNING id"), {"email": email, "password": password_hash}).scalar_one()
        result = connection.execute(text("INSERT INTO cfg_user_role(user_id, role_id) SELECT :user_id, id FROM mst_role WHERE code='user'"), {"user_id": user_id})
        if result.rowcount != 1:  # Kegagalan konfigurasi membatalkan pembuatan akun.
            raise RuntimeError("Role user tidak tersedia")

def find_user(email):
    with get_engine().connect() as connection:
        row = connection.execute(text("SELECT id, email, password_hash, is_active FROM mst_user WHERE email = :email"), {"email": email}).mappings().first()
        return dict(row) if row else None

def create_session(token_hash, user_id, expires_at):
    with get_engine().begin() as connection:
        connection.execute(text("INSERT INTO trx_user_session(token_hash, user_id, expires_at) VALUES (:token, :user_id, :expires)"), {"token": token_hash, "user_id": user_id, "expires": expires_at})

def find_session_user(token_hash):
    with get_engine().connect() as connection:
        row = connection.execute(text("SELECT u.id, u.email FROM mst_user u JOIN trx_user_session s ON s.user_id=u.id WHERE s.token_hash=:token AND s.expires_at > now() AND u.is_active"), {"token": token_hash}).mappings().first()
        return dict(row) if row else None

def delete_session(token_hash):
    with get_engine().begin() as connection:
        connection.execute(text("DELETE FROM trx_user_session WHERE token_hash=:token"), {"token": token_hash})


def account_permissions(user_id):
    """Ambil hak dari identitas yang diverifikasi, bukan ID dari client."""
    with get_engine().connect() as connection:
        roles = connection.execute(text("SELECT r.code, r.name FROM mst_role r JOIN cfg_user_role ur ON ur.role_id=r.id WHERE ur.user_id=:user_id ORDER BY r.code"), {"user_id": user_id}).mappings().all()
        permissions = connection.execute(text("SELECT DISTINCT p.code FROM mst_permission p JOIN cfg_role_permission rp ON rp.permission_id=p.id JOIN cfg_user_role ur ON ur.role_id=rp.role_id WHERE ur.user_id=:user_id ORDER BY p.code"), {"user_id": user_id}).scalars().all()
        return [dict(role) for role in roles], list(permissions)


def change_password(token_hash, current_password, new_password):
    """Kunci akun dan cabut sesi lain dalam transaksi yang sama."""
    from fastapi import HTTPException
    from app.core.security import hash_password, verify_password
    with get_engine().begin() as connection:
        row = connection.execute(text("SELECT u.id, u.password_hash FROM mst_user u JOIN trx_user_session s ON s.user_id=u.id WHERE s.token_hash=:token AND s.expires_at > now() AND u.is_active FOR UPDATE OF u"), {"token": token_hash}).mappings().first()
        if not row: raise HTTPException(401, "Silakan login")
        if not verify_password(current_password, row['password_hash']): raise HTTPException(400, "Sandi saat ini salah")
        if verify_password(new_password, row['password_hash']): raise HTTPException(422, "Sandi baru harus berbeda")
        connection.execute(text("UPDATE mst_user SET password_hash=:password WHERE id=:uid"), {"password": hash_password(new_password), "uid": row['id']})
        connection.execute(text("DELETE FROM trx_user_session WHERE user_id=:uid AND token_hash <> :token"), {"uid": row['id'], "token": token_hash})


def authenticate_and_create_session(email, password, dummy_hash, token_hash, expires_at):
    """Serialisasi login dan penggantian sandi pada baris akun yang sama."""
    from fastapi import HTTPException
    from app.core.security import verify_password
    with get_engine().begin() as connection:
        row = connection.execute(text("SELECT id, email, password_hash, is_active FROM mst_user WHERE email=:email FOR UPDATE"), {"email": email}).mappings().first()
        valid = verify_password(password, row['password_hash'] if row else dummy_hash)
        if not row or not valid or not row['is_active']:
            raise HTTPException(401, "Email atau password salah")
        connection.execute(text("INSERT INTO trx_user_session(token_hash, user_id, expires_at) VALUES (:token, :user_id, :expires)"), {"token": token_hash, "user_id": row['id'], "expires": expires_at})
        return {'id': row['id'], 'email': row['email']}


def list_sessions(user_id, current_token_hash, limit, offset):
    """Hanya kembalikan sesi milik pengguna, tanpa hash token."""
    with get_engine().connect() as connection:
        rows = connection.execute(text("SELECT session_id,created_at,expires_at,(token_hash=:token) AS is_current FROM trx_user_session WHERE user_id=:uid AND expires_at>now() ORDER BY created_at DESC,session_id LIMIT :limit OFFSET :offset"), {'uid':user_id,'token':current_token_hash,'limit':limit,'offset':offset}).mappings().all()
        return [dict(row) for row in rows]

def revoke_session(user_id, session_id, current_token_hash):
    """Cabut sesi yang dicari hanya jika dimiliki akun terautentikasi."""
    with get_engine().begin() as connection:
        row = connection.execute(text('DELETE FROM trx_user_session WHERE user_id=:uid AND session_id=:id RETURNING token_hash'), {'uid':user_id,'id':session_id}).mappings().first()
        if not row: return None
        return row['token_hash'] == current_token_hash
