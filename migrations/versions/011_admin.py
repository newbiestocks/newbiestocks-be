"""Hak administrasi dan audit perubahan role."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "011_admin"
down_revision = "010_news"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("role_audit", sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True), sa.Column("actor_id", sa.BigInteger(), sa.ForeignKey("mst_user.id", ondelete="SET NULL"), nullable=True), sa.Column("target_id", sa.BigInteger(), sa.ForeignKey("mst_user.id", ondelete="SET NULL"), nullable=True), sa.Column("action", sa.String(40), nullable=False), sa.Column("details", JSONB, nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.create_index("ix_role_audit_target", "role_audit", ["target_id", "id"])
    op.execute("INSERT INTO mst_permission(code, description) VALUES ('user.view', 'Lihat daftar pengguna'), ('role.manage', 'Kelola penugasan role')")
    op.execute("INSERT INTO cfg_role_permission(role_id, permission_id) SELECT r.id,p.id FROM mst_role r JOIN mst_permission p ON (p.code='user.view' AND r.code IN ('admin','super_admin')) OR (p.code='role.manage' AND r.code='super_admin')")

def downgrade():
    op.execute("DELETE FROM mst_permission WHERE code IN ('user.view','role.manage')")
    op.drop_table("role_audit")
