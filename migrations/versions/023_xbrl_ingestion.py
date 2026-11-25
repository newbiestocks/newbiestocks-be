"""Penyimpanan dokumen dan fakta mentah XBRL dengan provenance."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "023_xbrl_ingestion"
down_revision = "022_source_preferences"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "xbrl_document",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("symbol", sa.String(16), nullable=False),
        sa.Column("filing_ref", sa.String(200), nullable=True),
        sa.Column("source_url", sa.String(2048), nullable=False),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("taxonomy_version", sa.String(80), nullable=False),
        sa.Column("taxonomy_namespaces", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("entry_point", sa.String(80), nullable=False, server_default="unknown"),
        sa.Column("report_scope", sa.String(20), nullable=False, server_default="unknown"),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("fact_count", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="parsed_unmapped"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("sha256", name="uq_xbrl_document_sha256"),
        sa.CheckConstraint("file_size > 0", name="ck_xbrl_document_file_size"),
        sa.CheckConstraint("fact_count >= 0", name="ck_xbrl_document_fact_count"),
        sa.CheckConstraint("report_scope IN ('consolidated','standalone','unknown')", name="ck_xbrl_document_scope"),
        sa.CheckConstraint("status IN ('received','parsed_unmapped','mapped_review','approved','rejected')", name="ck_xbrl_document_status"),
    )
    op.create_index("ix_xbrl_document_symbol_available", "xbrl_document", ["symbol", "available_at"])
    op.create_index("ix_xbrl_document_taxonomy_entry", "xbrl_document", ["taxonomy_version", "entry_point"])

    op.create_table(
        "xbrl_fact",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("document_id", sa.BigInteger(), sa.ForeignKey("xbrl_document.id", ondelete="CASCADE"), nullable=False),
        sa.Column("fact_index", sa.Integer(), nullable=False),
        sa.Column("concept_qname", sa.String(512), nullable=False),
        sa.Column("namespace_uri", sa.String(512), nullable=False),
        sa.Column("local_name", sa.String(255), nullable=False),
        sa.Column("context_ref", sa.String(255), nullable=False),
        sa.Column("entity_identifier", sa.String(255), nullable=True),
        sa.Column("entity_scheme", sa.String(512), nullable=True),
        sa.Column("period_instant", sa.Date(), nullable=True),
        sa.Column("period_start", sa.Date(), nullable=True),
        sa.Column("period_end", sa.Date(), nullable=True),
        sa.Column("dimensions", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("unit_ref", sa.String(255), nullable=True),
        sa.Column("unit_measure", sa.String(512), nullable=True),
        sa.Column("decimals", sa.String(20), nullable=True),
        sa.Column("precision", sa.String(20), nullable=True),
        sa.Column("xml_lang", sa.String(20), nullable=True),
        sa.Column("is_nil", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("raw_value", sa.Text(), nullable=True),
        sa.Column("numeric_value", sa.Numeric(38, 10), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("document_id", "fact_index", name="uq_xbrl_fact_document_index"),
    )
    op.create_index("ix_xbrl_fact_document_concept", "xbrl_fact", ["document_id", "namespace_uri", "local_name"])
    op.create_index("ix_xbrl_fact_period", "xbrl_fact", ["period_end", "period_instant"])
    op.create_index("ix_xbrl_fact_dimensions", "xbrl_fact", ["dimensions"], postgresql_using="gin")


def downgrade():
    bind = op.get_bind()
    count = bind.execute(sa.text("SELECT (SELECT count(*) FROM xbrl_fact) + (SELECT count(*) FROM xbrl_document)")).scalar()
    if count:
        raise RuntimeError("Downgrade ditolak: dokumen/fakta XBRL sudah tersimpan. Ekspor dan rekonsiliasi data terlebih dahulu.")
    op.drop_index("ix_xbrl_fact_dimensions", table_name="xbrl_fact")
    op.drop_index("ix_xbrl_fact_period", table_name="xbrl_fact")
    op.drop_index("ix_xbrl_fact_document_concept", table_name="xbrl_fact")
    op.drop_table("xbrl_fact")
    op.drop_index("ix_xbrl_document_taxonomy_entry", table_name="xbrl_document")
    op.drop_index("ix_xbrl_document_symbol_available", table_name="xbrl_document")
    op.drop_table("xbrl_document")
