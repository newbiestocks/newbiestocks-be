"""Uji baseline riset: point-in-time, purge, dan akses metadata."""
import math
import os
import secrets
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from app.modules.models import training


def sample_rows(count=180):
    rows = []
    for index in range(count):
        day = date(2025,1,1) + timedelta(days=index)
        stamp = datetime.combine(day,time(9),tzinfo=timezone.utc)
        price = Decimal(str(round(100 + 10 * math.sin(index / 7) + index / 100, 6)))
        rows.append({'market_date':day,'close_price':price,'source_timestamp':stamp,'fetched_at':stamp + timedelta(hours=1)})
    return rows

def test_training_is_time_ordered_and_uncalibrated():
    rows = sample_rows(); cutoff = datetime(2026,1,1,tzinfo=timezone.utc)
    artifact, evaluation = training.fit(rows, cutoff)
    assert evaluation['last_train_label_date'] < evaluation['test_start']
    assert evaluation['calibration'] == 'not_calibrated' and evaluation['deployment'] == 'research_only'
    assert evaluation['balanced_accuracy'] is not None
    assert evaluation['f1_positive'] is not None
    assert evaluation['walk_forward']['status'] in {'research_review_only', 'no_demonstrated_edge', 'insufficient_walk_forward_evidence'}
    assert evaluation['walk_forward']['weighted_majority_baseline_accuracy'] is not None
    assert evaluation['deployment_gate']['eligible'] is False
    assert evaluation['deployment_gate']['status'] == 'blocked_research_only'
    assert 'probability_calibrated' in evaluation['deployment_gate']['blocking_reasons']
    assert 'transaction_costs_and_slippage_evaluated' in evaluation['deployment_gate']['blocking_reasons']
    assert artifact['features'] == ['return_5','return_20','sma_5_over_20']
    assert training.fit(rows, cutoff) == (artifact,evaluation)
    # Mengubah periode test tidak boleh mengubah statistik atau bobot training.
    changed = [{**row, 'close_price':row['close_price'] * (Decimal('1.1') if str(row['market_date']) >= evaluation['test_start'] else Decimal('1'))} for row in rows]
    changed_artifact, _ = training.fit(changed, cutoff)
    assert changed_artifact == artifact
    late = [{**row, 'fetched_at':cutoff} for row in rows]
    with pytest.raises(ValueError, match='point-in-time'): training.fit(late, cutoff)

@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Memerlukan database test khusus')
def test_model_registry_requires_permission_and_hides_artifact():
    from app.core.security import hash_token
    from app.db.connection import get_engine
    from app.main import app
    from app.modules.auth import repository
    engine = get_engine(); suffix = secrets.token_hex(8)
    emails = [f'model-{suffix}-{index}@example.invalid' for index in range(2)]
    tokens = [secrets.token_urlsafe(32),secrets.token_urlsafe(32)]
    version = f'test-{suffix}'; ids = []
    try:
        for email, token in zip(emails,tokens):
            repository.create_user(email,'test-only'); user = repository.find_user(email); ids.append(user['id'])
            repository.create_session(hash_token(token),user['id'],datetime.now(timezone.utc)+timedelta(hours=1))
        with engine.begin() as conn:
            conn.execute(text("INSERT INTO cfg_user_role(user_id,role_id) SELECT :id,id FROM mst_role WHERE code='super_admin'"), {'id':ids[0]})
            conn.execute(text("INSERT INTO model_registry(version,model_type,status,symbol,source,feature_version,training_cutoff,dataset_hash,artifact_hash,artifact,evaluation) VALUES (:version,'test','research','BBCA','test','v1',now(),:hash,:hash,'{}'::jsonb,'{}'::jsonb)"), {'version':version,'hash':'a'*64})
        with TestClient(app) as admin, TestClient(app) as user:
            assert admin.get('/api/v1/models').status_code == 401
            admin.cookies.set('newbiestock_session',tokens[0]); user.cookies.set('newbiestock_session',tokens[1])
            assert user.get('/api/v1/models').status_code == 403
            response = admin.get('/api/v1/models?limit=100')
            row = next(item for item in response.json()['data'] if item['version'] == version)
            assert 'artifact' not in row and row['status'] == 'research'
    finally:
        with engine.begin() as conn:
            conn.execute(text('DELETE FROM model_registry WHERE version=:version'), {'version':version})
            for email in emails: conn.execute(text('DELETE FROM mst_user WHERE email=:email'), {'email':email})

@pytest.mark.skipif(os.environ.get('APP_ENV') != 'test', reason='Memerlukan database test khusus')
def test_training_cli_persists_auditable_research_model():
    import subprocess
    import sys
    from pathlib import Path
    from app.db.connection import get_engine
    db = get_engine(); suffix = secrets.token_hex(7)
    source, version = f'train-{suffix}', f'train-{suffix}'
    try:
        with db.begin() as conn:
            for row in sample_rows():
                conn.execute(text("INSERT INTO market_close(symbol,market_date,close_price,source,source_timestamp,fetched_at,data_status) VALUES ('BBCA',:day,:price,:source,:stamp,:fetched,'historical')"), {'day':row['market_date'],'price':row['close_price'],'source':source,'stamp':row['source_timestamp'],'fetched':row['fetched_at']})
        command = [sys.executable,'-m','scripts.research.train_model','--symbol','BBCA','--source',source,'--version',version,'--cutoff','2026-01-01T00:00:00Z']
        result = subprocess.run(command,cwd=Path(__file__).resolve().parents[1],env={**os.environ,'APP_ENV':'test'},capture_output=True,text=True)
        assert result.returncode == 0, result.stderr
        duplicate = subprocess.run(command,cwd=Path(__file__).resolve().parents[1],env={**os.environ,'APP_ENV':'test'},capture_output=True,text=True)
        assert duplicate.returncode != 0
        with db.connect() as conn:
            model = conn.execute(text('SELECT status,dataset_hash,artifact_hash,evaluation FROM model_registry WHERE version=:version'), {'version':version}).mappings().one()
            assert model['status'] == 'research' and len(model['dataset_hash']) == 64 and len(model['artifact_hash']) == 64
            assert model['evaluation']['calibration'] == 'not_calibrated'
    finally:
        with db.begin() as conn:
            conn.execute(text('DELETE FROM model_registry WHERE version=:version'), {'version':version})
            conn.execute(text('DELETE FROM market_close WHERE source=:source'), {'source':source})
