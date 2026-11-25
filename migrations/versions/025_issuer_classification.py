"""Registry klasifikasi issuer IDX-IC dengan evidence dan approval."""
from alembic import op
import sqlalchemy as sa

revision = "025_issuer_classification"
down_revision = "024_portfolio_dividends"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "issuer_classification",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("symbol", sa.String(16), nullable=False),
        sa.Column("classification_system", sa.String(20), nullable=False),
        sa.Column("sector_code", sa.String(30), nullable=False),
        sa.Column("sector_name", sa.String(120), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.Column("source_url", sa.String(2048), nullable=False),
        sa.Column("source_published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("evidence_ref", sa.String(255), nullable=False),
        sa.Column("review_status", sa.String(16), nullable=False, server_default="pending"),
        sa.Column("reviewer_id", sa.BigInteger(), sa.ForeignKey("mst_user.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("review_note", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint(
            "symbol", "classification_system", "effective_from", "source_url",
            name="uq_issuer_classification_evidence",
        ),
        sa.CheckConstraint("symbol ~ '^[A-Z0-9.^-]{1,16}$'", name="ck_issuer_classification_symbol"),
        sa.CheckConstraint("length(trim(classification_system)) > 0", name="ck_issuer_classification_system"),
        sa.CheckConstraint("length(trim(sector_code)) > 0 AND length(trim(sector_name)) > 0", name="ck_issuer_classification_sector"),
        sa.CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_issuer_classification_effective_period"),
        sa.CheckConstraint("source_url LIKE 'https://%'", name="ck_issuer_classification_https"),
        sa.CheckConstraint("length(trim(evidence_ref)) > 0", name="ck_issuer_classification_evidence"),
        sa.CheckConstraint(
            "source_published_at IS NULL OR source_published_at <= available_at",
            name="ck_issuer_classification_availability",
        ),
        sa.CheckConstraint(
            "review_status IN ('pending','approved','rejected')",
            name="ck_issuer_classification_review_status",
        ),
        sa.CheckConstraint(
            "(review_status = 'pending' AND reviewer_id IS NULL AND reviewed_at IS NULL) OR "
            "(review_status IN ('approved','rejected') AND reviewer_id IS NOT NULL AND reviewed_at IS NOT NULL AND reviewed_at >= available_at)",
            name="ck_issuer_classification_review_evidence",
        ),
    )
    op.create_index(
        "ix_issuer_classification_symbol_period",
        "issuer_classification",
        ["symbol", "classification_system", "effective_from", "effective_to"],
    )
    op.create_index(
        "ix_issuer_classification_approved",
        "issuer_classification",
        ["classification_system", "review_status", "available_at", "reviewed_at"],
    )
    op.execute(
        "INSERT INTO mst_permission(code,description) "
        "VALUES ('issuer.classification.manage','Review klasifikasi sektor emiten dengan evidence')"
    )
    op.execute(
        "INSERT INTO cfg_role_permission(role_id,permission_id) "
        "SELECT r.id,p.id FROM mst_role r CROSS JOIN mst_permission p "
        "WHERE r.code='super_admin' AND p.code='issuer.classification.manage'"
    )


def downgrade():
    bind = op.get_bind()
    count = bind.execute(sa.text("SELECT count(*) FROM issuer_classification")).scalar()
    if count:
        raise RuntimeError(
            "Downgrade ditolak: registry klasifikasi issuer berisi evidence. Ekspor dan rekonsiliasi terlebih dahulu."
        )
    op.execute("DELETE FROM mst_permission WHERE code='issuer.classification.manage'")
    op.drop_index("ix_issuer_classification_approved", table_name="issuer_classification")
    op.drop_index("ix_issuer_classification_symbol_period", table_name="issuer_classification")
    op.drop_table("issuer_classification")
