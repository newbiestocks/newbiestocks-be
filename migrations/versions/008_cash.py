"""Mutasi kas portofolio yang dapat diaudit."""
from alembic import op
import sqlalchemy as sa

revision = "008_cash"
down_revision = "007_risk"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("portfolio_cash_entry", sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True), sa.Column("portfolio_id", sa.BigInteger(), sa.ForeignKey("portfolio.id", ondelete="RESTRICT"), nullable=False), sa.Column("request_id", sa.String(36), nullable=False), sa.Column("direction", sa.String(10), nullable=False), sa.Column("amount", sa.Numeric(24, 2), nullable=False), sa.Column("note", sa.String(200), nullable=False, server_default=""), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()), sa.UniqueConstraint("portfolio_id", "request_id", name="uq_portfolio_cash_request"), sa.CheckConstraint("direction IN ('DEPOSIT','WITHDRAW') AND amount > 0", name="ck_portfolio_cash_entry"))
    op.create_index("ix_portfolio_cash_entries", "portfolio_cash_entry", ["portfolio_id", "id"])

def downgrade():
    op.drop_table("portfolio_cash_entry")
