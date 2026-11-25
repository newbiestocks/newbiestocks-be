"""Preferensi sumber data per pengguna."""
from alembic import op
import sqlalchemy as sa

revision = "022_source_preferences"
down_revision = "021_market_screener"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "user_source_preference",
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("mst_user.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("price_source", sa.String(100), nullable=True),
        sa.Column("fundamental_source", sa.String(100), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade():
    op.drop_table("user_source_preference")
