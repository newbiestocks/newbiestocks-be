"""Add structured personal trading journal entries."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "035_trade_journal_entries"
down_revision = "034_market_sync_runtime_config"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "portfolio_trade_journal",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("portfolio_id", sa.BigInteger(), sa.ForeignKey("portfolio.id", ondelete="CASCADE"), nullable=False),
        sa.Column("transaction_id", sa.BigInteger(), sa.ForeignKey("portfolio_transaction.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("mst_user.id", ondelete="CASCADE"), nullable=False),
        sa.Column("thesis", sa.Text(), nullable=False, server_default=""),
        sa.Column("setup", sa.String(120), nullable=False, server_default=""),
        sa.Column("execution_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("emotion", sa.String(120), nullable=False, server_default=""),
        sa.Column("lesson", sa.Text(), nullable=False, server_default=""),
        sa.Column("tags", JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("portfolio_id", "transaction_id", name="uq_portfolio_trade_journal_transaction"),
        sa.CheckConstraint("jsonb_typeof(tags) = 'array'", name="ck_portfolio_trade_journal_tags_array"),
    )
    op.create_index(
        "ix_portfolio_trade_journal_user_updated",
        "portfolio_trade_journal",
        ["user_id", "updated_at"],
    )


def downgrade():
    op.drop_index("ix_portfolio_trade_journal_user_updated", table_name="portfolio_trade_journal")
    op.drop_table("portfolio_trade_journal")
