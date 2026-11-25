"""Data penutupan historis dengan provenance."""
from alembic import op
import sqlalchemy as sa

revision = "004_market"
down_revision = "003_favorites"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("market_close", sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True), sa.Column("symbol", sa.String(16), nullable=False), sa.Column("market_date", sa.Date(), nullable=False), sa.Column("close_price", sa.Numeric(24, 6), nullable=False), sa.Column("source", sa.String(100), nullable=False), sa.Column("source_timestamp", sa.DateTime(timezone=True), nullable=False), sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()), sa.Column("data_status", sa.String(16), nullable=False, server_default="historical"), sa.CheckConstraint("close_price > 0", name="ck_market_close_positive"), sa.UniqueConstraint("symbol", "market_date", "source", name="uq_market_close_source"))
    op.create_index("ix_market_close_symbol_date", "market_close", ["symbol", "market_date"])
    op.execute("INSERT INTO mst_permission(code, description) VALUES ('market.view', 'Lihat data pasar')")
    op.execute("INSERT INTO cfg_role_permission(role_id, permission_id) SELECT r.id, p.id FROM mst_role r CROSS JOIN mst_permission p WHERE p.code='market.view'")

def downgrade():
    op.execute("DELETE FROM mst_permission WHERE code='market.view'")
    op.drop_table("market_close")
