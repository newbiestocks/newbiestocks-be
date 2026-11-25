"""Pembatalan transaksi dan mutasi kas portofolio lewat entri pembalik, plus audit."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "020_portfolio_reversal"
down_revision = "019_user_settings"
branch_labels = None
depends_on = None

def upgrade():
    # Transaksi saham: baris pembalik menunjuk baris asli lewat reversal_of.
    # Baris asli TIDAK diubah atau dihapus; status "dibatalkan" diturunkan dari keberadaan baris pembalik.
    op.add_column("portfolio_transaction", sa.Column("reversal_of", sa.BigInteger(), sa.ForeignKey("portfolio_transaction.id", ondelete="RESTRICT"), nullable=True))
    op.add_column("portfolio_transaction", sa.Column("reversal_reason", sa.String(200), nullable=True))
    op.create_check_constraint("ck_portfolio_tx_reversal_reason", "portfolio_transaction", "reversal_of IS NULL OR reversal_reason IS NOT NULL")
    # Unik parsial: satu transaksi hanya bisa dibatalkan satu kali.
    op.create_index("uq_portfolio_tx_reversal", "portfolio_transaction", ["reversal_of"], unique=True, postgresql_where=sa.text("reversal_of IS NOT NULL"))
    # Mutasi kas: pola yang sama.
    op.add_column("portfolio_cash_entry", sa.Column("reversal_of", sa.BigInteger(), sa.ForeignKey("portfolio_cash_entry.id", ondelete="RESTRICT"), nullable=True))
    op.add_column("portfolio_cash_entry", sa.Column("reversal_reason", sa.String(200), nullable=True))
    op.create_check_constraint("ck_portfolio_cash_reversal_reason", "portfolio_cash_entry", "reversal_of IS NULL OR reversal_reason IS NOT NULL")
    op.create_index("uq_portfolio_cash_reversal", "portfolio_cash_entry", ["reversal_of"], unique=True, postgresql_where=sa.text("reversal_of IS NOT NULL"))
    # Jejak audit khusus portofolio (siapa, kapan, apa, sebelum/sesudah).
    op.create_table("portfolio_audit", sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True), sa.Column("portfolio_id", sa.BigInteger(), sa.ForeignKey("portfolio.id", ondelete="RESTRICT"), nullable=False), sa.Column("actor_id", sa.BigInteger(), sa.ForeignKey("mst_user.id", ondelete="SET NULL"), nullable=True), sa.Column("action", sa.String(40), nullable=False), sa.Column("details", JSONB, nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.create_index("ix_portfolio_audit_portfolio", "portfolio_audit", ["portfolio_id", "id"])

def downgrade():
    # Menghapus kolom pembalik saat sudah ada entri pembalik akan merusak ledger, jadi ditolak.
    bind = op.get_bind()
    used = bind.execute(sa.text("SELECT (SELECT count(*) FROM portfolio_transaction WHERE reversal_of IS NOT NULL) + (SELECT count(*) FROM portfolio_cash_entry WHERE reversal_of IS NOT NULL)")).scalar()
    if used:
        raise RuntimeError("Downgrade ditolak: sudah ada entri pembalik. Hapus manual hanya setelah rekonsiliasi.")
    op.drop_table("portfolio_audit")
    op.drop_index("uq_portfolio_cash_reversal", table_name="portfolio_cash_entry")
    op.drop_constraint("ck_portfolio_cash_reversal_reason", "portfolio_cash_entry", type_="check")
    op.drop_column("portfolio_cash_entry", "reversal_reason")
    op.drop_column("portfolio_cash_entry", "reversal_of")
    op.drop_index("uq_portfolio_tx_reversal", table_name="portfolio_transaction")
    op.drop_constraint("ck_portfolio_tx_reversal_reason", "portfolio_transaction", type_="check")
    op.drop_column("portfolio_transaction", "reversal_reason")
    op.drop_column("portfolio_transaction", "reversal_of")
