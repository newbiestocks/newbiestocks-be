"""Store public IDX end-of-day summaries separately from OHLCV bars."""
from alembic import op
import sqlalchemy as sa

revision = "031_bei_eod_summary"
down_revision = "030_market_provider_preferences"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "bei_eod_summary",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("symbol", sa.String(16), nullable=False),
        sa.Column("market_date", sa.Date(), nullable=False),
        sa.Column("high_price", sa.Numeric(20, 6), nullable=True),
        sa.Column("low_price", sa.Numeric(20, 6), nullable=True),
        sa.Column("close_price", sa.Numeric(20, 6), nullable=True),
        sa.Column("change_value", sa.Numeric(20, 6), nullable=True),
        sa.Column("volume", sa.Numeric(24, 4), nullable=True),
        sa.Column("transaction_value", sa.Numeric(24, 4), nullable=True),
        sa.Column("frequency", sa.BigInteger(), nullable=True),
        sa.Column("source", sa.String(40), nullable=False, server_default="bei.public.eod"),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("symbol ~ '^[A-Z0-9.^-]{1,16}$'", name="ck_bei_eod_summary_symbol"),
        sa.CheckConstraint("high_price IS NULL OR high_price >= 0", name="ck_bei_eod_summary_high_nonnegative"),
        sa.CheckConstraint("low_price IS NULL OR low_price >= 0", name="ck_bei_eod_summary_low_nonnegative"),
        sa.CheckConstraint("close_price IS NULL OR close_price >= 0", name="ck_bei_eod_summary_close_nonnegative"),
        sa.CheckConstraint("volume IS NULL OR volume >= 0", name="ck_bei_eod_summary_volume_nonnegative"),
        sa.CheckConstraint("transaction_value IS NULL OR transaction_value >= 0", name="ck_bei_eod_summary_value_nonnegative"),
        sa.CheckConstraint("frequency IS NULL OR frequency >= 0", name="ck_bei_eod_summary_frequency_nonnegative"),
        sa.UniqueConstraint("symbol", "market_date", "source", name="uq_bei_eod_summary_symbol_date_source"),
    )
    op.create_index("ix_bei_eod_summary_date_symbol", "bei_eod_summary", ["market_date", "symbol"])
    op.create_index("ix_bei_eod_summary_symbol_date", "bei_eod_summary", ["symbol", sa.text("market_date DESC")])


def downgrade():
    op.drop_index("ix_bei_eod_summary_symbol_date", table_name="bei_eod_summary")
    op.drop_index("ix_bei_eod_summary_date_symbol", table_name="bei_eod_summary")
    op.drop_table("bei_eod_summary")
