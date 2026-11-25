"""Registry model riset dan metadata evaluasi."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = '017_model_registry'
down_revision = '016_notification_settings'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('model_registry', sa.Column('id',sa.BigInteger(),sa.Identity(),primary_key=True), sa.Column('version',sa.String(64),nullable=False,unique=True), sa.Column('model_type',sa.String(40),nullable=False), sa.Column('status',sa.String(20),nullable=False), sa.Column('symbol',sa.String(16),nullable=False), sa.Column('source',sa.String(100),nullable=False), sa.Column('feature_version',sa.String(40),nullable=False), sa.Column('training_cutoff',sa.DateTime(timezone=True),nullable=False), sa.Column('dataset_hash',sa.String(64),nullable=False), sa.Column('artifact_hash',sa.String(64),nullable=False), sa.Column('artifact',JSONB,nullable=False), sa.Column('evaluation',JSONB,nullable=False), sa.Column('created_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()))
    op.execute("INSERT INTO mst_permission(code,description) VALUES ('model.manage','Lihat metadata model riset')")
    op.execute("INSERT INTO cfg_role_permission(role_id,permission_id) SELECT r.id,p.id FROM mst_role r CROSS JOIN mst_permission p WHERE r.code='super_admin' AND p.code='model.manage'")

def downgrade():
    op.execute("DELETE FROM mst_permission WHERE code='model.manage'")
    op.drop_table('model_registry')
