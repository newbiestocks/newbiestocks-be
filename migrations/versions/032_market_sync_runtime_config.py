"""Persist editable global market-sync runtime configuration."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "034_market_sync_runtime_config"
down_revision = "033_trailing_provenance"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "system_market_sync_config",
        sa.Column("id", sa.SmallInteger(), primary_key=True),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("schedule_time", sa.Time(), nullable=False, server_default="18:30:00"),
        sa.Column("timezone", sa.String(64), nullable=False, server_default="Asia/Jakarta"),
        sa.Column("provider", sa.String(32), nullable=False, server_default="api.co.id"),
        sa.Column("api_co_id_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("yahoo_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("max_symbols", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("expected_symbol_count", sa.Integer(), nullable=True),
        sa.Column("max_pages", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("retries", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("retry_delay_seconds", sa.Numeric(8, 2), nullable=False, server_default="5"),
        sa.Column("symbol_timeout_seconds", sa.Integer(), nullable=False, server_default="900"),
        sa.Column("pause_seconds", sa.Numeric(8, 2), nullable=False, server_default="1"),
        sa.Column("health_check_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("health_max_age_minutes", sa.Integer(), nullable=False, server_default="1500"),
        sa.Column("last_run_local_date", sa.Date(), nullable=True),
        sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_run_status", sa.String(20), nullable=True),
        sa.Column("updated_by", sa.BigInteger(), sa.ForeignKey("mst_user.id", ondelete="SET NULL"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("id = 1", name="ck_system_market_sync_config_singleton"),
        sa.CheckConstraint("provider IN ('api.co.id','yahoo.finance')", name="ck_market_sync_provider"),
        sa.CheckConstraint("max_symbols >= 0", name="ck_market_sync_max_symbols"),
        sa.CheckConstraint("expected_symbol_count IS NULL OR expected_symbol_count > 0", name="ck_market_sync_expected_count"),
        sa.CheckConstraint("max_pages BETWEEN 1 AND 20", name="ck_market_sync_max_pages"),
        sa.CheckConstraint("retries BETWEEN 0 AND 10", name="ck_market_sync_retries"),
        sa.CheckConstraint("retry_delay_seconds BETWEEN 0 AND 3600", name="ck_market_sync_retry_delay"),
        sa.CheckConstraint("symbol_timeout_seconds BETWEEN 30 AND 7200", name="ck_market_sync_timeout"),
        sa.CheckConstraint("pause_seconds BETWEEN 0 AND 300", name="ck_market_sync_pause"),
        sa.CheckConstraint("health_max_age_minutes BETWEEN 60 AND 10080", name="ck_market_sync_health_age"),
    )
    op.create_table(
        "system_market_sync_config_audit",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("actor_id", sa.BigInteger(), sa.ForeignKey("mst_user.id", ondelete="SET NULL"), nullable=True),
        sa.Column("before_config", JSONB, nullable=False),
        sa.Column("after_config", JSONB, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.execute("INSERT INTO system_market_sync_config(id) VALUES (1)")
    op.execute("INSERT INTO mst_permission(code,description) VALUES ('market.sync.config.manage','Ubah konfigurasi sinkronisasi pasar')")
    op.execute("""
        INSERT INTO cfg_role_permission(role_id,permission_id)
        SELECT r.id,p.id FROM mst_role r CROSS JOIN mst_permission p
        WHERE r.code='super_admin' AND p.code='market.sync.config.manage'
    """)


def downgrade():
    op.execute("DELETE FROM cfg_role_permission WHERE permission_id IN (SELECT id FROM mst_permission WHERE code='market.sync.config.manage')")
    op.execute("DELETE FROM mst_permission WHERE code='market.sync.config.manage'")
    op.drop_table("system_market_sync_config_audit")
    op.drop_table("system_market_sync_config")
