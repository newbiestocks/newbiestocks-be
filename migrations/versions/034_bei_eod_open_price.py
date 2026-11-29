"""Store the opening price explicitly reported in BEI EOD files."""
from alembic import op
import sqlalchemy as sa

revision = '034_bei_eod_open_price'
down_revision = '033_trailing_provenance'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('bei_eod_summary', sa.Column('open_price', sa.Numeric(24, 6), nullable=True))
    op.create_check_constraint('ck_bei_eod_summary_open_positive', 'bei_eod_summary', 'open_price IS NULL OR open_price > 0')


def downgrade():
    op.drop_constraint('ck_bei_eod_summary_open_positive', 'bei_eod_summary', type_='check')
    op.drop_column('bei_eod_summary', 'open_price')
