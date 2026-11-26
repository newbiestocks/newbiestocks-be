"""Add listing date and listed-share metadata to the IDX issuer master."""
from alembic import op
import sqlalchemy as sa

revision = "027_issuer_master_metadata"
down_revision = "026_market_intelligence"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("idx_issuer_universe", sa.Column("listing_date", sa.Date(), nullable=True))
    op.add_column("idx_issuer_universe", sa.Column("listed_shares", sa.Numeric(24, 0), nullable=True))
    op.create_check_constraint(
        "ck_idx_issuer_listed_shares_nonnegative",
        "idx_issuer_universe",
        "listed_shares IS NULL OR listed_shares >= 0",
    )


def downgrade():
    bind = op.get_bind()
    used = bind.execute(sa.text("""SELECT count(*) FROM idx_issuer_universe
        WHERE listing_date IS NOT NULL OR listed_shares IS NOT NULL""")).scalar()
    if used:
        raise RuntimeError(
            "Downgrade ditolak: metadata tanggal pencatatan/jumlah saham sudah tersimpan. "
            "Ekspor dan rekonsiliasi data terlebih dahulu."
        )
    op.drop_constraint(
        "ck_idx_issuer_listed_shares_nonnegative",
        "idx_issuer_universe",
        type_="check",
    )
    op.drop_column("idx_issuer_universe", "listed_shares")
    op.drop_column("idx_issuer_universe", "listing_date")
