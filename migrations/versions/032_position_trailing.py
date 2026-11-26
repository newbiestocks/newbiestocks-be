"""Add position-scoped trailing state and append-only observations."""
from alembic import op
import sqlalchemy as sa

revision = '032_position_trailing'
down_revision = '031_bei_eod_summary'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('position_trailing_state',
        sa.Column('kind', sa.String(12), primary_key=True),
        sa.Column('account_id', sa.BigInteger(), primary_key=True),
        sa.Column('symbol', sa.String(16), primary_key=True),
        sa.Column('cycle_id', sa.String(36), nullable=False),
        sa.Column('peak_price', sa.Numeric(24, 6), nullable=False),
        sa.Column('atr', sa.Numeric(24, 6), nullable=False),
        sa.Column('stop_price', sa.Numeric(24, 6), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("kind IN ('paper','portfolio')", name='ck_trailing_kind'))
    op.create_table('position_trailing_history',
        sa.Column('id', sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column('kind', sa.String(12), nullable=False),
        sa.Column('account_id', sa.BigInteger(), nullable=False),
        sa.Column('symbol', sa.String(16), nullable=False),
        sa.Column('cycle_id', sa.String(36), nullable=False),
        sa.Column('peak_price', sa.Numeric(24, 6), nullable=False),
        sa.Column('atr', sa.Numeric(24, 6), nullable=False),
        sa.Column('stop_price', sa.Numeric(24, 6), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.create_index('ix_trailing_history_position', 'position_trailing_history', ['kind', 'account_id', 'symbol', 'id'])


def downgrade():
    op.drop_index('ix_trailing_history_position', table_name='position_trailing_history')
    op.drop_table('position_trailing_history')
    op.drop_table('position_trailing_state')
