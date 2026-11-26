"""Persist opaque provider cursors so interrupted market syncs can resume."""
from alembic import op
import sqlalchemy as sa

revision = "029_market_sync_checkpoint"
down_revision = "028_api_co_id_quota"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "market_sync_checkpoint",
        sa.Column("provider", sa.String(80), nullable=False),
        sa.Column("symbol", sa.String(16), nullable=False),
        sa.Column("request_start", sa.Date(), nullable=True),
        sa.Column("request_end", sa.Date(), nullable=True),
        sa.Column("incremental_mode", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("explicit_start_mode", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("recheck_days", sa.Integer(), nullable=True),
        sa.Column("next_cursor", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("provider", "symbol", name="pk_market_sync_checkpoint"),
        sa.CheckConstraint("symbol ~ '^[A-Z0-9.^-]{1,16}$'", name="ck_market_sync_checkpoint_symbol"),
        sa.CheckConstraint("length(next_cursor) > 0", name="ck_market_sync_checkpoint_cursor_nonempty"),
        sa.CheckConstraint("recheck_days IS NULL OR recheck_days BETWEEN 0 AND 30", name="ck_market_sync_checkpoint_recheck_days"),
    )


def downgrade():
    bind = op.get_bind()
    pending = bind.execute(sa.text(
        "SELECT count(*) FROM market_sync_checkpoint"
    )).scalar()
    if pending:
        raise RuntimeError(
            "Downgrade ditolak: masih ada checkpoint pagination aktif. "
            "Selesaikan atau ekspor status sinkronisasi sebelum menghapus tabel."
        )
    op.drop_table("market_sync_checkpoint")
