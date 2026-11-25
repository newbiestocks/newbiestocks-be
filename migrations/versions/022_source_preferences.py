"""Preferensi sumber data per pengguna."""
from alembic import op
import sqlalchemy as sa

revision = "022_source_preferences"
down_revision = "021_market_screener"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("user_setting", sa.Column("price_source", sa.String(100), nullable=True))
    op.add_column("user_setting", sa.Column("fundamental_source", sa.String(100), nullable=True))


def downgrade():
    op.drop_column("user_setting", "fundamental_source")
    op.drop_column("user_setting", "price_source")
