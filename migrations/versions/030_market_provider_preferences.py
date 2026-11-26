"""Persist per-user delayed-market and Api.co.id verification preferences."""
from alembic import op
import sqlalchemy as sa

revision = "030_market_provider_preferences"
down_revision = "029_market_sync_checkpoint"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "user_market_provider_preference",
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("mst_user.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("primary_provider", sa.String(40), nullable=False, server_default="bei_delayed"),
        sa.Column("api_co_id_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("api_co_id_mode", sa.String(20), nullable=False, server_default="candidate"),
        sa.Column("api_co_id_verify", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("api_co_id_auto", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("api_co_id_max_candidates", sa.Integer(), nullable=False, server_default="20"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("primary_provider IN ('bei_delayed')", name="ck_market_primary_provider"),
        sa.CheckConstraint("api_co_id_mode IN ('candidate','watchlist','all','manual')", name="ck_api_co_id_mode"),
        sa.CheckConstraint("api_co_id_max_candidates BETWEEN 1 AND 50", name="ck_api_co_id_max_candidates"),
    )


def downgrade():
    op.drop_table("user_market_provider_preference")
