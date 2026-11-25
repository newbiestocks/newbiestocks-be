"""Persist validated Market Intelligence outputs with source provenance."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "026_market_intelligence"
down_revision = "025_issuer_classification"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "idx_issuer_universe",
        sa.Column("symbol", sa.String(16), primary_key=True),
        sa.Column("issuer_name", sa.String(255), nullable=True),
        sa.Column("listing_board", sa.String(80), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("source_url", sa.String(2048), nullable=True),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("symbol ~ '^[A-Z0-9.^-]{1,16}
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("symbol", sa.String(16), nullable=False),
        sa.Column("signal_date", sa.Date(), nullable=False),
        sa.Column("target_date", sa.Date(), nullable=True),
        sa.Column("source", sa.String(100), nullable=False),
        sa.Column("market_date", sa.Date(), nullable=True),
        sa.Column("source_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("signal", sa.String(16), nullable=False),
        sa.Column("score", sa.Numeric(6, 2), nullable=True),
        sa.Column("confidence", sa.Numeric(6, 2), nullable=True),
        sa.Column("data_status", sa.String(24), nullable=False),
        sa.Column("rationale", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("risk_notes", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("symbol", "signal_date", "source", name="uq_market_signal_daily_source"),
        sa.CheckConstraint("signal IN ('BUY','HOLD','SELL','NO SIGNAL')", name="ck_market_signal_type"),
        sa.CheckConstraint("score IS NULL OR (score >= 0 AND score <= 100)", name="ck_market_signal_score"),
        sa.CheckConstraint("confidence IS NULL OR (confidence >= 0 AND confidence <= 100)", name="ck_market_signal_confidence"),
        sa.CheckConstraint("data_status IN ('validated','insufficient_data','stale','invalid')", name="ck_market_signal_data_status"),
        sa.CheckConstraint("symbol ~ '^[A-Z0-9.^-]{1,16}$'", name="ck_market_signal_symbol"),
    )
    op.create_index("ix_market_signal_date_signal", "market_signal", ["signal_date", "signal", "symbol"])
    op.create_index("ix_market_signal_symbol_date", "market_signal", ["symbol", "signal_date"])


def downgrade():
    op.drop_index("ix_market_signal_symbol_date", table_name="market_signal")
    op.drop_index("ix_market_signal_date_signal", table_name="market_signal")
    op.drop_table("market_signal")
    op.drop_table("idx_issuer_universe")
", name="ck_idx_issuer_universe_symbol"),
    )
    op.create_table(
        "market_signal",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("symbol", sa.String(16), nullable=False),
        sa.Column("signal_date", sa.Date(), nullable=False),
        sa.Column("target_date", sa.Date(), nullable=True),
        sa.Column("source", sa.String(100), nullable=False),
        sa.Column("market_date", sa.Date(), nullable=True),
        sa.Column("source_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("signal", sa.String(16), nullable=False),
        sa.Column("score", sa.Numeric(6, 2), nullable=True),
        sa.Column("confidence", sa.Numeric(6, 2), nullable=True),
        sa.Column("data_status", sa.String(24), nullable=False),
        sa.Column("rationale", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("risk_notes", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("symbol", "signal_date", "source", name="uq_market_signal_daily_source"),
        sa.CheckConstraint("signal IN ('BUY','HOLD','SELL','NO SIGNAL')", name="ck_market_signal_type"),
        sa.CheckConstraint("score IS NULL OR (score >= 0 AND score <= 100)", name="ck_market_signal_score"),
        sa.CheckConstraint("confidence IS NULL OR (confidence >= 0 AND confidence <= 100)", name="ck_market_signal_confidence"),
        sa.CheckConstraint("data_status IN ('validated','insufficient_data','stale','invalid')", name="ck_market_signal_data_status"),
        sa.CheckConstraint("symbol ~ '^[A-Z0-9.^-]{1,16}$'", name="ck_market_signal_symbol"),
    )
    op.create_index("ix_market_signal_date_signal", "market_signal", ["signal_date", "signal", "symbol"])
    op.create_index("ix_market_signal_symbol_date", "market_signal", ["symbol", "signal_date"])


def downgrade():
    op.drop_index("ix_market_signal_symbol_date", table_name="market_signal")
    op.drop_index("ix_market_signal_date_signal", table_name="market_signal")
    op.drop_table("market_signal")
