"""Portofolio manual dan transaksi yang tidak terhubung broker."""
from alembic import op
import sqlalchemy as sa

revision = "005_portfolio"
down_revision = "004_market"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("portfolio", sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True), sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("mst_user.id", ondelete="RESTRICT"), nullable=False), sa.Column("name", sa.String(80), nullable=False), sa.Column("opening_cash", sa.Numeric(24, 2), nullable=False), sa.Column("cash", sa.Numeric(24, 2), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()), sa.CheckConstraint("opening_cash >= 0 AND cash >= 0", name="ck_portfolio_cash_nonnegative"))
    op.create_index("ix_portfolio_owner", "portfolio", ["user_id", "id"])
    op.create_table("portfolio_position", sa.Column("portfolio_id", sa.BigInteger(), sa.ForeignKey("portfolio.id", ondelete="RESTRICT"), primary_key=True), sa.Column("symbol", sa.String(12), primary_key=True), sa.Column("quantity", sa.BigInteger(), nullable=False), sa.Column("cost_basis", sa.Numeric(24, 2), nullable=False), sa.CheckConstraint("quantity >= 0 AND cost_basis >= 0", name="ck_position_nonnegative"))
    op.create_table("portfolio_transaction", sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True), sa.Column("portfolio_id", sa.BigInteger(), sa.ForeignKey("portfolio.id", ondelete="RESTRICT"), nullable=False), sa.Column("request_id", sa.String(36), nullable=False), sa.Column("symbol", sa.String(12), nullable=False), sa.Column("side", sa.String(4), nullable=False), sa.Column("quantity", sa.BigInteger(), nullable=False), sa.Column("price", sa.Numeric(20, 2), nullable=False), sa.Column("fee", sa.Numeric(24, 2), nullable=False), sa.Column("gross", sa.Numeric(24, 2), nullable=False), sa.Column("realized_pnl", sa.Numeric(24, 2), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()), sa.UniqueConstraint("portfolio_id", "request_id", name="uq_portfolio_request"), sa.CheckConstraint("side IN ('BUY','SELL') AND quantity > 0 AND price > 0 AND fee >= 0", name="ck_portfolio_trade"))
    op.create_index("ix_portfolio_transactions", "portfolio_transaction", ["portfolio_id", "id"])
    op.execute("INSERT INTO mst_permission(code, description) VALUES ('portfolio.view', 'Lihat portofolio sendiri'), ('portfolio.manage', 'Kelola portofolio sendiri')")
    op.execute("INSERT INTO cfg_role_permission(role_id, permission_id) SELECT r.id, p.id FROM mst_role r CROSS JOIN mst_permission p WHERE p.code IN ('portfolio.view', 'portfolio.manage')")

def downgrade():
    op.execute("DELETE FROM mst_permission WHERE code IN ('portfolio.view', 'portfolio.manage')")
    op.drop_table("portfolio_transaction")
    op.drop_table("portfolio_position")
    op.drop_table("portfolio")
