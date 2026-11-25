"""Riwayat simulasi backtest milik pengguna."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = '012_backtest'
down_revision = '011_admin'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('backtest_run', sa.Column('id', sa.BigInteger(), sa.Identity(), primary_key=True), sa.Column('user_id', sa.BigInteger(), sa.ForeignKey('mst_user.id', ondelete='RESTRICT'), nullable=False), sa.Column('request_id', sa.String(36), nullable=False), sa.Column('request_hash', sa.String(64), nullable=False), sa.Column('strategy_version', sa.String(40), nullable=False), sa.Column('parameters', JSONB, nullable=False), sa.Column('result', JSONB, nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()), sa.UniqueConstraint('user_id','request_id',name='uq_backtest_request'))
    op.create_index('ix_backtest_owner','backtest_run',['user_id','id'])
    op.execute("INSERT INTO mst_permission(code,description) VALUES ('backtest.run','Jalankan dan lihat backtest sendiri')")
    op.execute("INSERT INTO cfg_role_permission(role_id,permission_id) SELECT r.id,p.id FROM mst_role r CROSS JOIN mst_permission p WHERE p.code='backtest.run'")

def downgrade():
    op.execute("DELETE FROM mst_permission WHERE code='backtest.run'")
    op.drop_table('backtest_run')
