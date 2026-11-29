"""Expose a shared, non-materialized BEI history query without copying observations."""
from alembic import op

revision = '037_shared_bei_history'
down_revision = '036_current_market_signal'
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""CREATE VIEW bei_price_history AS
        SELECT id,symbol,market_date,open_price,high_price,low_price,close_price,change_value,
               volume,transaction_value,frequency,source,source_url,fetched_at,
               NULL::timestamptz AS source_timestamp,'historical'::text AS data_status
        FROM bei_eod_summary WHERE source='bei.public.eod'""")


def downgrade():
    op.execute('DROP VIEW bei_price_history')
