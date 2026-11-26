"""Persist monthly Api.co.id request reservations for quota enforcement."""
from alembic import op
import sqlalchemy as sa

revision = "028_api_co_id_quota"
down_revision = "027_issuer_master_metadata"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "provider_api_usage",
        sa.Column("provider", sa.String(80), nullable=False),
        sa.Column("usage_month", sa.Date(), nullable=False),
        sa.Column("hit_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("hit_limit", sa.Integer(), nullable=False, server_default="500"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("provider", "usage_month", name="pk_provider_api_usage"),
        sa.CheckConstraint("hit_count >= 0", name="ck_provider_api_usage_count_nonnegative"),
        sa.CheckConstraint("hit_limit > 0", name="ck_provider_api_usage_limit_positive"),
        sa.CheckConstraint("hit_count <= hit_limit", name="ck_provider_api_usage_within_limit"),
    )


def downgrade():
    bind = op.get_bind()
    used = bind.execute(sa.text(
        "SELECT count(*) FROM provider_api_usage WHERE hit_count > 0"
    )).scalar()
    if used:
        raise RuntimeError(
            "Downgrade ditolak: catatan pemakaian API sudah tersimpan. "
            "Ekspor dan rekonsiliasi data kuota sebelum menghapus tabel."
        )
    op.drop_table("provider_api_usage")
