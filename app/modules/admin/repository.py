"""Query pengguna dan perubahan role yang diaudit."""
import json
from fastapi import HTTPException
from sqlalchemy import bindparam, text
from app.core.security import hash_token
from app.db.connection import get_engine

class BootstrapError(ValueError):
    """Kegagalan bootstrap yang aman ditampilkan di terminal."""

LOCK_KEY = 902341001  # Serialisasi perubahan role dan bootstrap dalam semua worker.

def list_users(limit, offset):
    with get_engine().connect() as connection:
        rows = connection.execute(text("""SELECT u.id,u.email,u.is_active,u.created_at,COALESCE(array_agg(r.code ORDER BY r.code) FILTER (WHERE r.code IS NOT NULL), ARRAY[]::varchar[]) AS roles FROM mst_user u LEFT JOIN cfg_user_role ur ON ur.user_id=u.id LEFT JOIN mst_role r ON r.id=ur.role_id GROUP BY u.id ORDER BY u.id LIMIT :limit OFFSET :offset"""), {'limit':limit, 'offset':offset}).mappings().all()
        return [dict(row) for row in rows]

def list_roles():
    with get_engine().connect() as connection:
        rows = connection.execute(text("""SELECT r.code,r.name,COALESCE(array_agg(p.code ORDER BY p.code) FILTER (WHERE p.code IS NOT NULL),ARRAY[]::varchar[]) AS permissions FROM mst_role r LEFT JOIN cfg_role_permission rp ON rp.role_id=r.id LEFT JOIN mst_permission p ON p.id=rp.permission_id GROUP BY r.id ORDER BY r.code""")).mappings().all()
        return [dict(row) for row in rows]

def assign_roles(token, target_id, roles):
    if len(roles) != 1:
        raise HTTPException(422, 'Setiap akun harus memiliki tepat satu role')
    with get_engine().begin() as connection:
        connection.execute(text("SELECT pg_advisory_xact_lock(:key)"), {'key':LOCK_KEY})
        # Validasi ulang token dan permission setelah mengambil kunci perubahan role.
        actor = connection.execute(text("""SELECT DISTINCT u.id FROM mst_user u JOIN trx_user_session s ON s.user_id=u.id JOIN cfg_user_role ur ON ur.user_id=u.id JOIN cfg_role_permission rp ON rp.role_id=ur.role_id JOIN mst_permission p ON p.id=rp.permission_id WHERE s.token_hash=:token AND s.expires_at>now() AND u.is_active AND p.code='role.manage'"""), {'token':hash_token(token)}).scalar_one_or_none()
        if actor is None: raise HTTPException(403, 'Izin administrasi tidak tersedia')
        target = connection.execute(text('SELECT id,is_active FROM mst_user WHERE id=:id FOR UPDATE'), {'id':target_id}).mappings().first()
        if not target: raise HTTPException(404, 'Pengguna tidak ditemukan')
        query = text('SELECT id,code FROM mst_role WHERE code IN :codes').bindparams(bindparam('codes', expanding=True))
        new_roles = connection.execute(query, {'codes':roles}).mappings().all()
        if len(new_roles) != len(roles): raise HTTPException(422, 'Ada role yang tidak dikenal')
        previous = list(connection.execute(text('SELECT r.code FROM mst_role r JOIN cfg_user_role ur ON ur.role_id=r.id WHERE ur.user_id=:id ORDER BY r.code'), {'id':target_id}).scalars().all())
        if target['is_active'] and 'super_admin' in previous and 'super_admin' not in roles:
            count = connection.execute(text("SELECT count(DISTINCT u.id) FROM mst_user u JOIN cfg_user_role ur ON ur.user_id=u.id JOIN mst_role r ON r.id=ur.role_id WHERE u.is_active AND r.code='super_admin'" )).scalar_one()
            if count <= 1: raise HTTPException(409, 'Super Admin aktif terakhir tidak dapat dihapus')
        if previous == roles: return {'id':target_id, 'roles':roles, 'changed':False}
        connection.execute(text('DELETE FROM cfg_user_role WHERE user_id=:id'), {'id':target_id})
        for role in new_roles:
            connection.execute(text('INSERT INTO cfg_user_role(user_id,role_id) VALUES (:uid,:rid)'), {'uid':target_id,'rid':role['id']})
        connection.execute(text("INSERT INTO role_audit(actor_id,target_id,action,details) VALUES (:actor,:target,'assign_roles',CAST(:details AS jsonb))"), {'actor':actor,'target':target_id,'details':json.dumps({'before':previous,'after':roles})})
        return {'id':target_id, 'roles':roles, 'changed':True}


def list_permissions():
    with get_engine().connect() as connection:
        return [dict(row) for row in connection.execute(text('SELECT code,description FROM mst_permission ORDER BY code')).mappings().all()]

def configure_permissions(token, role_code, permissions):
    with get_engine().begin() as connection:
        connection.execute(text("SELECT pg_advisory_xact_lock(:key)"), {'key':LOCK_KEY})
        actor = connection.execute(text("""SELECT DISTINCT u.id FROM mst_user u JOIN trx_user_session s ON s.user_id=u.id JOIN cfg_user_role ur ON ur.user_id=u.id JOIN cfg_role_permission rp ON rp.role_id=ur.role_id JOIN mst_permission p ON p.id=rp.permission_id WHERE s.token_hash=:token AND s.expires_at>now() AND u.is_active AND p.code='role.manage'"""), {'token':hash_token(token)}).scalar_one_or_none()
        if actor is None: raise HTTPException(403, 'Izin administrasi tidak tersedia')
        role = connection.execute(text('SELECT id,code FROM mst_role WHERE code=:code FOR UPDATE'), {'code':role_code}).mappings().first()
        if not role: raise HTTPException(404, 'Role tidak ditemukan')
        if role_code == 'super_admin' and not {'role.manage','user.view','account.view'}.issubset(permissions):
            raise HTTPException(409, 'Permission dasar Super Admin tidak dapat dihapus')
        query = text('SELECT id,code FROM mst_permission WHERE code IN :codes').bindparams(bindparam('codes', expanding=True))
        requested = connection.execute(query, {'codes':permissions}).mappings().all()
        if len(requested) != len(permissions): raise HTTPException(422, 'Ada permission yang tidak dikenal')
        previous = list(connection.execute(text('SELECT p.code FROM mst_permission p JOIN cfg_role_permission rp ON rp.permission_id=p.id WHERE rp.role_id=:id ORDER BY p.code'), {'id':role['id']}).scalars().all())
        if previous == permissions: return {'role':role_code,'permissions':permissions,'changed':False}
        connection.execute(text('DELETE FROM cfg_role_permission WHERE role_id=:id'), {'id':role['id']})
        for item in requested:
            connection.execute(text('INSERT INTO cfg_role_permission(role_id,permission_id) VALUES (:role,:permission)'), {'role':role['id'], 'permission':item['id']})
        connection.execute(text("INSERT INTO role_audit(actor_id,target_id,action,details) VALUES (:actor,NULL,'set_permissions',CAST(:details AS jsonb))"), {'actor':actor,'details':json.dumps({'role':role_code,'before':previous,'after':permissions})})
        return {'role':role_code,'permissions':permissions,'changed':True}


def bootstrap_first_admin(email, password):
    """Bootstrap lokal hanya jika belum ada Super Admin aktif."""
    from app.core.security import verify_password
    with get_engine().begin() as connection:
        connection.execute(text('SELECT pg_advisory_xact_lock(:key)'), {'key': LOCK_KEY})
        existing = connection.execute(text("SELECT count(DISTINCT u.id) FROM mst_user u JOIN cfg_user_role ur ON ur.user_id=u.id JOIN mst_role r ON r.id=ur.role_id WHERE u.is_active AND r.code='super_admin'")).scalar_one()
        if existing: raise BootstrapError('Super Admin aktif sudah ada; gunakan menu administrasi.')
        user = connection.execute(text('SELECT id,password_hash FROM mst_user WHERE email=:email AND is_active FOR UPDATE'), {'email':email.strip().lower()}).mappings().first()
        if not user or not verify_password(password, user['password_hash']): raise BootstrapError('Email atau sandi tidak valid.')
        previous = list(connection.execute(text('SELECT r.code FROM mst_role r JOIN cfg_user_role ur ON ur.role_id=r.id WHERE ur.user_id=:id ORDER BY r.code'), {'id':user['id']}).scalars().all())
        connection.execute(text('DELETE FROM cfg_user_role WHERE user_id=:uid'), {'uid':user['id']})
        inserted = connection.execute(text("INSERT INTO cfg_user_role(user_id,role_id) SELECT :uid,id FROM mst_role WHERE code='super_admin'"), {'uid':user['id']})
        if inserted.rowcount != 1: raise BootstrapError('Role Super Admin tidak tersedia atau sudah dimiliki akun.')
        connection.execute(text("INSERT INTO role_audit(actor_id,target_id,action,details) VALUES (:id,:id,'bootstrap_super_admin',CAST(:details AS jsonb))"), {'id':user['id'], 'details':json.dumps({'before':previous,'after':['super_admin']})})


def set_user_status(token, target_id, active):
    """Perubahan status dicatat dan sesi target dicabut saat dinonaktifkan."""
    with get_engine().begin() as connection:
        connection.execute(text('SELECT pg_advisory_xact_lock(:key)'), {'key':LOCK_KEY})
        actor = connection.execute(text("""SELECT DISTINCT u.id FROM mst_user u JOIN trx_user_session s ON s.user_id=u.id JOIN cfg_user_role ur ON ur.user_id=u.id JOIN cfg_role_permission rp ON rp.role_id=ur.role_id JOIN mst_permission p ON p.id=rp.permission_id WHERE s.token_hash=:token AND s.expires_at>now() AND u.is_active AND p.code='user.update'"""), {'token':hash_token(token)}).scalar_one_or_none()
        if actor is None: raise HTTPException(403, 'Izin administrasi tidak tersedia')
        target = connection.execute(text('SELECT id,is_active FROM mst_user WHERE id=:id FOR UPDATE'), {'id':target_id}).mappings().first()
        if not target: raise HTTPException(404, 'Pengguna tidak ditemukan')
        if target['is_active'] == active: return {'id':target_id,'is_active':active,'changed':False}
        if not active:
            has_super = connection.execute(text("SELECT EXISTS(SELECT 1 FROM cfg_user_role ur JOIN mst_role r ON r.id=ur.role_id WHERE ur.user_id=:id AND r.code='super_admin')"), {'id':target_id}).scalar_one()
            if has_super:
                count = connection.execute(text("SELECT count(DISTINCT u.id) FROM mst_user u JOIN cfg_user_role ur ON ur.user_id=u.id JOIN mst_role r ON r.id=ur.role_id WHERE u.is_active AND r.code='super_admin'")).scalar_one()
                if count <= 1: raise HTTPException(409, 'Super Admin aktif terakhir tidak dapat dinonaktifkan')
        connection.execute(text('UPDATE mst_user SET is_active=:active WHERE id=:id'), {'id':target_id, 'active':active})
        if not active: connection.execute(text('DELETE FROM trx_user_session WHERE user_id=:id'), {'id':target_id})
        connection.execute(text("INSERT INTO role_audit(actor_id,target_id,action,details) VALUES (:actor,:target,'user_status',CAST(:details AS jsonb))"), {'actor':actor,'target':target_id,'details':json.dumps({'before':target['is_active'],'after':active})})
        return {'id':target_id,'is_active':active,'changed':True}

_AUDIT_FILTERED_SQL = """
    WITH audit_rows AS (
        SELECT a.id,a.action,a.details,a.created_at,
               actor.email AS actor_email,target.email AS target_email,
               COALESCE(a.details->>'category', 'update') AS category,
               COALESCE(a.details->>'outcome', 'success') AS outcome
        FROM role_audit a
        LEFT JOIN mst_user actor ON actor.id=a.actor_id
        LEFT JOIN mst_user target ON target.id=a.target_id
    )
    SELECT {projection} FROM audit_rows
    WHERE (CAST(:category AS text) IS NULL OR category=CAST(:category AS text))
      AND (CAST(:method AS text) IS NULL
           OR details->>'method'=CAST(:method AS text)
           OR (CAST(:method AS text)='UPDATE' AND details->>'method'='PATCH'))
      AND (CAST(:outcome AS text) IS NULL OR outcome=CAST(:outcome AS text))
      AND (CAST(:search AS text) IS NULL OR concat_ws(' ',actor_email,target_email,action,
           details->>'path',details->>'method',details->>'role') ILIKE :search ESCAPE '\\')
"""


def _audit_params(category, outcome, search, method=None):
    # User search is a literal substring, including percent and underscore.
    query = search.strip() if search else ''
    query = query.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
    return {'category': category, 'outcome': outcome, 'search': '%' + query + '%' if query else None, 'method': method}


def list_audit(limit, offset, category=None, outcome=None, search=None, method=None):
    params = {**_audit_params(category, outcome, search, method), 'limit': limit, 'offset': offset}
    with get_engine().connect() as connection:
        rows = connection.execute(text(_AUDIT_FILTERED_SQL.format(
            projection='id,action,details,created_at,actor_email,target_email'
        ) + ' ORDER BY id DESC LIMIT :limit OFFSET :offset'), params).mappings().all()
        return [dict(row) for row in rows]


def count_audit(category=None, outcome=None, search=None, method=None):
    with get_engine().connect() as connection:
        return connection.execute(text(_AUDIT_FILTERED_SQL.format(projection='count(*)')),
                                  _audit_params(category, outcome, search, method)).scalar_one()


def list_issuer_classifications(review_status, limit, offset):
    with get_engine().connect() as connection:
        rows = connection.execute(text("""
            SELECT c.id, c.symbol, c.classification_system, c.sector_code,
                   c.sector_name, c.effective_from, c.effective_to,
                   c.source_url, c.source_published_at, c.available_at,
                   c.evidence_ref, c.review_status, c.reviewer_id,
                   c.reviewed_at, c.review_note, c.created_at,
                   reviewer.email AS reviewer_email
            FROM issuer_classification c
            LEFT JOIN mst_user reviewer ON reviewer.id=c.reviewer_id
            WHERE (:status='all' OR c.review_status=:status)
            ORDER BY c.id DESC
            LIMIT :limit OFFSET :offset
        """), {"status": review_status, "limit": limit, "offset": offset}).mappings().all()
        return [dict(row) for row in rows]


def review_issuer_classification(actor_id, classification_id, review_status, review_note):
    with get_engine().begin() as connection:
        row = connection.execute(text("""
            SELECT id, symbol, classification_system, sector_code, sector_name,
                   effective_from, effective_to, source_url, available_at,
                   review_status
            FROM issuer_classification WHERE id=:id FOR UPDATE
        """), {"id": classification_id}).mappings().first()
        if row is None:
            raise HTTPException(404, "Klasifikasi issuer tidak ditemukan")
        if row["review_status"] != "pending":
            raise HTTPException(409, "Klasifikasi sudah direview; buat evidence baru untuk koreksi")
        updated = connection.execute(text("""
            UPDATE issuer_classification
            SET review_status=:status, reviewer_id=:actor, reviewed_at=GREATEST(now(), available_at),
                review_note=:note
            WHERE id=:id AND review_status='pending'
            RETURNING id, symbol, classification_system, sector_code, sector_name,
                      effective_from, effective_to, source_url, available_at,
                      review_status, reviewer_id, reviewed_at, review_note
        """), {
            "status": review_status, "actor": actor_id,
            "note": review_note, "id": classification_id,
        }).mappings().one()
        connection.execute(text("""
            INSERT INTO role_audit(actor_id,target_id,action,details)
            VALUES (:actor,NULL,'issuer_classification_review',CAST(:details AS jsonb))
        """), {
            "actor": actor_id,
            "details": json.dumps({
                "classification_id": classification_id,
                "symbol": row["symbol"],
                "classification_system": row["classification_system"],
                "sector_code": row["sector_code"],
                "before": row["review_status"],
                "after": review_status,
                "review_note": review_note,
            }),
        })
        return dict(updated)
