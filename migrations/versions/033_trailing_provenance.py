"""Add provenance for trailing observations without changing existing values."""
from alembic import op
import sqlalchemy as sa

revision = '033_trailing_provenance'
down_revision = '032_position_trailing'
branch_labels = None
depends_on = None


def upgrade():
    for table in ('position_trailing_state', 'position_trailing_history'):
        op.add_column(table, sa.Column('source', sa.String(100), nullable=True))
        op.add_column(table, sa.Column('market_date', sa.Date(), nullable=True))
        op.add_column(table, sa.Column('previous_close', sa.Numeric(24, 6), nullable=True))
        op.add_column(table, sa.Column('tick_size', sa.Numeric(24, 6), nullable=True))


def downgrade():
    for table in ('position_trailing_history', 'position_trailing_state'):
        for column in ('tick_size', 'previous_close', 'market_date', 'source'):
            op.drop_column(table, column)
