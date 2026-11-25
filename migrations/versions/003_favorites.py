"""Daftar pantauan pribadi tanpa ketergantungan pada provider pasar."""
from alembic import op
import sqlalchemy as sa

revision = "003_favorites"
down_revision = "002_rbac"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("trx_user_favorite", sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("mst_user.id", ondelete="CASCADE"), primary_key=True), sa.Column("symbol", sa.String(12), primary_key=True), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.execute("INSERT INTO mst_permission(code, description) VALUES ('favorite.manage', 'Kelola daftar pantauan sendiri')")
    op.execute("INSERT INTO cfg_role_permission(role_id, permission_id) SELECT r.id, p.id FROM mst_role r CROSS JOIN mst_permission p WHERE p.code='favorite.manage'")

def downgrade():
    op.execute("DELETE FROM mst_permission WHERE code='favorite.manage'")
    op.drop_table("trx_user_favorite")
