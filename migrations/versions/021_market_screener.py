"""Kolom OHLCV dan snapshot indikator untuk Stock Screener."""
from alembic import op
import sqlalchemy as sa

revision = "021_market_screener"
down_revision = "020_portfolio_reversal"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("market_close", sa.Column("open_price", sa.Numeric(24, 6), nullable=True))
    op.add_column("market_close", sa.Column("high_price", sa.Numeric(24, 6), nullable=True))
    op.add_column("market_close", sa.Column("low_price", sa.Numeric(24, 6), nullable=True))
    op.add_column("market_close", sa.Column("volume", sa.Numeric(24, 4), nullable=True))
    op.create_check_constraint("ck_market_close_ohlc_complete", "market_close",
        "(open_price IS NULL AND high_price IS NULL AND low_price IS NULL) OR (open_price IS NOT NULL AND high_price IS NOT NULL AND low_price IS NOT NULL)")
    op.create_check_constraint("ck_market_close_ohlc_range", "market_close",
        "(high_price IS NULL AND low_price IS NULL) OR (open_price > 0 AND high_price > 0 AND low_price > 0 AND high_price >= low_price AND high_price >= close_price AND low_price <= close_price AND high_price >= open_price AND low_price <= open_price)")
    op.create_check_constraint("ck_market_close_volume_nonnegative", "market_close", "volume IS NULL OR volume >= 0")
    op.create_table(
        "market_indicator",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("symbol", sa.String(16), nullable=False),
        sa.Column("source", sa.String(100), nullable=False),
        sa.Column("market_date", sa.Date(), nullable=False),
        sa.Column("close_price", sa.Numeric(24, 6), nullable=False),
        sa.Column("source_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("observations", sa.Integer(), nullable=False),
        *[sa.Column(name, sa.Numeric(24, 6), nullable=True) for name in (
            "sma_5", "sma_20", "sma_50", "sma_200", "ema_9", "ema_21", "ema_50",
            "rsi_14", "macd_line", "macd_signal", "macd_histogram", "previous_20_high",
            "average_volume_20", "latest_volume", "volume_ratio_20")],
        sa.Column("calculated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("symbol", "source", name="uq_market_indicator_symbol_source"),
        sa.CheckConstraint("observations > 0", name="ck_market_indicator_observations"),
    )
    op.create_index("ix_market_indicator_source_symbol", "market_indicator", ["source", "symbol"])


def downgrade():
    bind = op.get_bind()
    used = bind.execute(sa.text("""SELECT
        (SELECT count(*) FROM market_indicator) +
        (SELECT count(*) FROM market_close WHERE open_price IS NOT NULL OR high_price IS NOT NULL
            OR low_price IS NOT NULL OR volume IS NOT NULL)""")).scalar()
    if used:
        raise RuntimeError("Downgrade ditolak: snapshot atau data OHLCV sudah tersimpan. Rekonsiliasi dan ekspor data terlebih dahulu.")
    op.drop_index("ix_market_indicator_source_symbol", table_name="market_indicator")
    op.drop_table("market_indicator")
    op.drop_constraint("ck_market_close_volume_nonnegative", "market_close", type_="check")
    op.drop_constraint("ck_market_close_ohlc_range", "market_close", type_="check")
    op.drop_constraint("ck_market_close_ohlc_complete", "market_close", type_="check")
    op.drop_column("market_close", "volume")
    op.drop_column("market_close", "low_price")
    op.drop_column("market_close", "high_price")
    op.drop_column("market_close", "open_price")
