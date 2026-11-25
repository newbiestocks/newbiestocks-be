"""Akun, posisi, dan transaksi simulasi paper trading."""
from alembic import op
import sqlalchemy as sa

revision = "009_paper"
down_revision = "008_cash"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("paper_account", sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True), sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("mst_user.id", ondelete="RESTRICT"), nullable=False), sa.Column("name", sa.String(80), nullable=False), sa.Column("initial_cash", sa.Numeric(24, 2), nullable=False), sa.Column("cash", sa.Numeric(24, 2), nullable=False), sa.Column("buy_fee", sa.Numeric(8, 6), nullable=False), sa.Column("sell_fee", sa.Numeric(8, 6), nullable=False), sa.Column("slippage", sa.Numeric(8, 6), nullable=False), sa.Column("risk_fraction", sa.Numeric(8, 6), nullable=False), sa.Column("max_portfolio_risk", sa.Numeric(8, 6), nullable=False), sa.Column("max_allocation", sa.Numeric(8, 6), nullable=False), sa.Column("lot_size", sa.Integer(), nullable=False), sa.Column("max_positions", sa.Integer(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.CheckConstraint("cash >= 0 AND initial_cash > 0", name="ck_paper_cash"))
    op.create_index("ix_paper_owner", "paper_account", ["user_id", "id"])
    op.create_table("paper_position", sa.Column("account_id", sa.BigInteger(), sa.ForeignKey("paper_account.id", ondelete="RESTRICT"), primary_key=True), sa.Column("symbol", sa.String(12), primary_key=True), sa.Column("quantity", sa.BigInteger(), nullable=False), sa.Column("cost_basis", sa.Numeric(24, 2), nullable=False), sa.Column("stop_price", sa.Numeric(20, 2), nullable=False), sa.Column("risk_at_stop", sa.Numeric(24, 2), nullable=False), sa.CheckConstraint("quantity >= 0 AND cost_basis >= 0 AND risk_at_stop >= 0", name="ck_paper_position"))
    op.create_table("paper_order", sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True), sa.Column("account_id", sa.BigInteger(), sa.ForeignKey("paper_account.id", ondelete="RESTRICT"), nullable=False), sa.Column("request_id", sa.String(36), nullable=False), sa.Column("symbol", sa.String(12), nullable=False), sa.Column("side", sa.String(4), nullable=False), sa.Column("quantity", sa.BigInteger(), nullable=False), sa.Column("reference_price", sa.Numeric(20, 2), nullable=False), sa.Column("stop_price", sa.Numeric(20, 2), nullable=True), sa.Column("liquid_shares", sa.BigInteger(), nullable=True), sa.Column("fill_price", sa.Numeric(20, 2), nullable=False), sa.Column("fee", sa.Numeric(24, 2), nullable=False), sa.Column("realized_pnl", sa.Numeric(24, 2), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()), sa.UniqueConstraint("account_id", "request_id", name="uq_paper_request"), sa.CheckConstraint("side IN ('BUY','SELL') AND quantity > 0 AND reference_price > 0 AND fill_price > 0 AND fee >= 0", name="ck_paper_order"))
    op.create_index("ix_paper_order_history", "paper_order", ["account_id", "id"])
    op.execute("INSERT INTO mst_permission(code, description) VALUES ('trading.paper', 'Kelola simulasi paper trading'), ('trading.history', 'Lihat histori paper trading')")
    op.execute("INSERT INTO cfg_role_permission(role_id, permission_id) SELECT r.id, p.id FROM mst_role r CROSS JOIN mst_permission p WHERE p.code IN ('trading.paper','trading.history')")

def downgrade():
    op.execute("DELETE FROM mst_permission WHERE code IN ('trading.paper','trading.history')")
    op.drop_table("paper_order")
    op.drop_table("paper_position")
    op.drop_table("paper_account")
