"""Uji hak administrasi, audit, dan pengamanan Super Admin."""
import os
import secrets
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Memerlukan database test khusus')
def test_role_assignment_requires_permission_and_is_audited():
    from app.core.security import hash_token
    from app.db.connection import get_engine
    from app.main import app
    from app.modules.auth import repository
    engine = get_engine()
    emails = [f'admin-test-{secrets.token_hex(8)}@example.invalid' for _ in range(2)]
    tokens = [secrets.token_urlsafe(32), secrets.token_urlsafe(32)]
    user_ids = []
    temporary_role = f'test_{secrets.token_hex(8)}'
    headers = {'Origin': 'http://localhost:5173'}
    try:
        for email, token in zip(emails, tokens):
            repository.create_user(email, 'test-only')
            user = repository.find_user(email)
            user_ids.append(user['id'])
            repository.create_session(hash_token(token), user['id'], datetime.now(timezone.utc) + timedelta(hours=1))
        with engine.begin() as connection:
            connection.execute(text("DELETE FROM cfg_user_role WHERE user_id=:uid"), {'uid':user_ids[0]})
            connection.execute(text("INSERT INTO cfg_user_role(user_id,role_id) SELECT :uid,id FROM mst_role WHERE code='super_admin'"), {'uid':user_ids[0]})
            connection.execute(text("INSERT INTO mst_role(code,name) VALUES (:code,'Test')"), {'code':temporary_role})
        with TestClient(app) as admin, TestClient(app) as normal:
            assert admin.get('/api/v1/users').status_code == 401
            admin.cookies.set('newbiestock_session', tokens[0]); normal.cookies.set('newbiestock_session', tokens[1])
            assert normal.get('/api/v1/users').status_code == 403
            assert normal.put(f'/api/v1/users/{user_ids[1]}/roles', headers=headers, json={'roles':['super_admin']}).status_code == 403
            assert admin.put(f'/api/v1/users/{user_ids[1]}/roles', json={'roles':['admin']}).status_code == 403
            assert admin.put(f'/api/v1/users/{user_ids[1]}/roles', headers=headers, json={'roles':['unknown']}).status_code == 422
            assert admin.put(f'/api/v1/users/{user_ids[1]}/roles', headers=headers, json={'roles':['admin','user']}).status_code == 422
            assert admin.put(f'/api/v1/users/{user_ids[1]}/roles', headers=headers, json={'roles':[]}).status_code == 422
            result = admin.put(f'/api/v1/users/{user_ids[1]}/roles', headers=headers, json={'roles':['admin']})
            assert result.status_code == 200 and result.json()['data']['changed'] is True
            assert normal.get('/api/v1/users').status_code == 200
            assert normal.get('/api/v1/roles').status_code == 403
            assert normal.get('/api/v1/permissions').status_code == 403
            assert admin.put('/api/v1/roles/super_admin/permissions', headers=headers, json={'permissions':['account.view']}).status_code == 409
            assert admin.put(f'/api/v1/roles/{temporary_role}/permissions', headers=headers, json={'permissions':['unknown']}).status_code == 422
            saved = admin.put(f'/api/v1/roles/{temporary_role}/permissions', headers=headers, json={'permissions':['market.view']})
            assert saved.status_code == 200 and saved.json()['data']['changed'] is True
            repeated = admin.put(f'/api/v1/roles/{temporary_role}/permissions', headers=headers, json={'permissions':['market.view']})
            assert repeated.status_code == 200 and repeated.json()['data']['changed'] is False
            assert normal.put(f'/api/v1/users/{user_ids[1]}/roles', headers=headers, json={'roles':['super_admin']}).status_code == 403
            result = admin.put(f'/api/v1/users/{user_ids[1]}/roles', headers=headers, json={'roles':['admin']})
            assert result.status_code == 200 and result.json()['data']['changed'] is False
            assert all('password_hash' not in row for row in admin.get('/api/v1/users?limit=100').json()['data'])
            with engine.connect() as connection:
                count = connection.execute(text("SELECT count(DISTINCT u.id) FROM mst_user u JOIN cfg_user_role ur ON ur.user_id=u.id JOIN mst_role r ON r.id=ur.role_id WHERE u.is_active AND r.code='super_admin'")).scalar_one()
                audit = connection.execute(text("SELECT details FROM role_audit WHERE actor_id=:actor AND target_id=:target AND action='assign_roles'"), {'actor':user_ids[0], 'target':user_ids[1]}).mappings().all()
                assert len(audit) == 1 and audit[0]['details']['after'] == ['admin']
            if count == 1:
                assert admin.put(f'/api/v1/users/{user_ids[0]}/roles', headers=headers, json={'roles':['user']}).status_code == 409
                assert admin.patch(f'/api/v1/users/{user_ids[0]}', headers=headers, json={'is_active':False}).status_code == 409
            assert normal.get('/api/v1/system/audit').status_code == 403
            assert normal.patch(f'/api/v1/users/{user_ids[0]}', headers=headers, json={'is_active':False}).status_code == 403
            assert admin.patch(f'/api/v1/users/{user_ids[1]}', json={'is_active':False}).status_code == 403
            assert admin.patch(f'/api/v1/users/{user_ids[1]}', headers=headers, json={'is_active':False}).status_code == 200
            assert normal.get('/api/v1/auth/me').status_code == 401
            assert admin.patch(f'/api/v1/users/{user_ids[1]}', headers=headers, json={'is_active':True}).status_code == 200
            assert normal.get('/api/v1/auth/me').status_code == 401
            audit = admin.get('/api/v1/system/audit?limit=100')
            assert audit.status_code == 200
            assert sum(row['action'] == 'user_status' and row['target_email'] == emails[1] for row in audit.json()['data']) == 2
    finally:
        with engine.begin() as connection:
            for uid in user_ids:
                connection.execute(text('DELETE FROM role_audit WHERE actor_id=:id OR target_id=:id'), {'id':uid})
            connection.execute(text('DELETE FROM mst_role WHERE code=:code'), {'code':temporary_role})
            for email in emails:
                connection.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email':email})

@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Memerlukan database test khusus')
def test_bootstrap_first_admin_is_local_and_non_repeatable():
    from app.core.security import hash_password
    from app.db.connection import get_engine
    from app.modules.admin.repository import BootstrapError, bootstrap_first_admin
    from app.modules.auth import repository
    engine = get_engine()
    email = f'bootstrap-{secrets.token_hex(8)}@example.invalid'
    uid = None
    try:
        repository.create_user(email, hash_password('test-password-123'))
        uid = repository.find_user(email)['id']
        with engine.connect() as connection:
            existing = connection.execute(text("SELECT count(DISTINCT u.id) FROM mst_user u JOIN cfg_user_role ur ON ur.user_id=u.id JOIN mst_role r ON r.id=ur.role_id WHERE u.is_active AND r.code='super_admin'")).scalar_one()
        with pytest.raises(BootstrapError):
            bootstrap_first_admin(email, 'wrong-password')
        if existing == 0:
            bootstrap_first_admin(email, 'test-password-123')
            roles, permissions = repository.account_permissions(uid)
            assert [role['code'] for role in roles] == ['super_admin']
            assert 'role.manage' in permissions
            with pytest.raises(BootstrapError): bootstrap_first_admin(email, 'test-password-123')
            with engine.connect() as connection:
                assert connection.execute(text("SELECT count(*) FROM role_audit WHERE target_id=:id AND action='bootstrap_super_admin'"), {'id':uid}).scalar_one() == 1
    finally:
        with engine.begin() as connection:
            if uid is not None: connection.execute(text('DELETE FROM role_audit WHERE target_id=:id'), {'id':uid})
            connection.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email':email})
