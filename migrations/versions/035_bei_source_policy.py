"""Retire provider switches and restrict external price storage to IHSG.

Run source cleanup with a backup before upgrade. Downgrade restores schema,
not deleted observations; restore observations from the separate backup.
"""
from alembic import op
import sqlalchemy as sa

revision = '035_bei_source_policy'
down_revision = '034_bei_eod_open_price'
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    remaining = connection.execute(sa.text("SELECT count(*) FROM market_close WHERE source <> 'yahoo.finance' OR symbol <> '^JKSE'")).scalar_one()
    preferences = connection.execute(sa.text('SELECT count(*) FROM user_market_provider_preference')).scalar_one()
    if remaining or preferences:
        raise RuntimeError('Backup and explicitly clean retired sources/preferences before migration 035')
    op.create_check_constraint('ck_market_close_ihsg_only', 'market_close', "source = 'yahoo.finance' AND symbol = '^JKSE'")
    op.drop_table('user_market_provider_preference')


def downgrade():
    op.drop_constraint('ck_market_close_ihsg_only', 'market_close', type_='check')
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
