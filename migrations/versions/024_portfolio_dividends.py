"""Tambahkan pencatatan penerimaan dividen kas portofolio."""
from alembic import op
import sqlalchemy as sa

revision = "024_portfolio_dividends"
down_revision = "023_xbrl_ingestion"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint("ck_portfolio_cash_entry", "portfolio_cash_entry", type_="check")
    op.create_check_constraint(
        "ck_portfolio_cash_entry",
        "portfolio_cash_entry",
        "direction IN ('DEPOSIT','WITHDRAW','DIVIDEND') AND amount > 0",
    )


def downgrade():
    bind = op.get_bind()
    count = bind.execute(sa.text(
        "SELECT count(*) FROM portfolio_cash_entry WHERE direction='DIVIDEND'"
    )).scalar()
    if count:
        raise RuntimeError(
            "Downgrade ditolak: entri DIVIDEND sudah tersimpan. Rekonsiliasi dan ekspor ledger terlebih dahulu."
        )
    op.drop_constraint("ck_portfolio_cash_entry", "portfolio_cash_entry", type_="check")
    op.create_check_constraint(
        "ck_portfolio_cash_entry",
        "portfolio_cash_entry",
        "direction IN ('DEPOSIT','WITHDRAW') AND amount > 0",
    )
