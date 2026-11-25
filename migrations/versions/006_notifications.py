"""Notifikasi dalam aplikasi per pengguna."""
from alembic import op
import sqlalchemy as sa

revision = "006_notifications"
down_revision = "005_portfolio"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("notification", sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True), sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("mst_user.id", ondelete="CASCADE"), nullable=False), sa.Column("kind", sa.String(40), nullable=False), sa.Column("message", sa.String(255), nullable=False), sa.Column("read_at", sa.DateTime(timezone=True), nullable=True), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.create_index("ix_notification_user_id", "notification", ["user_id", "id"])
    op.execute("INSERT INTO mst_permission(code, description) VALUES ('notification.manage', 'Lihat dan tandai notifikasi sendiri')")
    op.execute("INSERT INTO cfg_role_permission(role_id, permission_id) SELECT r.id, p.id FROM mst_role r CROSS JOIN mst_permission p WHERE p.code='notification.manage'")

def downgrade():
    op.execute("DELETE FROM mst_permission WHERE code='notification.manage'")
    op.drop_table("notification")
