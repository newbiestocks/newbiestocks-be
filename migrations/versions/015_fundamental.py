"""Observasi fundamental dengan waktu tersedia dan waktu impor."""
from alembic import op
import sqlalchemy as sa

revision = '015_fundamental'
down_revision = '014_calendar'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('stock_fundamental', sa.Column('id',sa.BigInteger(),sa.Identity(),primary_key=True), sa.Column('symbol',sa.String(16),nullable=False), sa.Column('fiscal_period',sa.Date(),nullable=False), sa.Column('metric',sa.String(40),nullable=False), sa.Column('value',sa.Numeric(24,6),nullable=False), sa.Column('unit',sa.String(40),nullable=False), sa.Column('source',sa.String(100),nullable=False), sa.Column('source_url',sa.String(2048),nullable=False), sa.Column('available_at',sa.DateTime(timezone=True),nullable=False), sa.Column('fetched_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()), sa.UniqueConstraint('symbol','fiscal_period','metric','source','available_at',name='uq_fundamental_version'))
    op.create_index('ix_fundamental_symbol','stock_fundamental',['symbol','fiscal_period','metric'])

def downgrade():
    op.drop_table('stock_fundamental')
