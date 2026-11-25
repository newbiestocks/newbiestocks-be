"""Role dan permission awal tanpa mengubah data akun yang ada."""
from alembic import op
import sqlalchemy as sa

revision = "002_rbac"
down_revision = "001_identity"
branch_labels = None
depends_on = None

def upgrade():
    # Role dan permission disimpan sebagai data agar tidak bergantung menu frontend.
    op.create_table("mst_role", sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True), sa.Column("code", sa.String(40), nullable=False, unique=True), sa.Column("name", sa.String(80), nullable=False))
    op.create_table("mst_permission", sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True), sa.Column("code", sa.String(80), nullable=False, unique=True), sa.Column("description", sa.String(255), nullable=False))
    op.create_table("cfg_role_permission", sa.Column("role_id", sa.BigInteger(), sa.ForeignKey("mst_role.id", ondelete="CASCADE"), primary_key=True), sa.Column("permission_id", sa.BigInteger(), sa.ForeignKey("mst_permission.id", ondelete="CASCADE"), primary_key=True))
    op.create_table("cfg_user_role", sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("mst_user.id", ondelete="CASCADE"), primary_key=True), sa.Column("role_id", sa.BigInteger(), sa.ForeignKey("mst_role.id", ondelete="CASCADE"), primary_key=True))
    op.execute("INSERT INTO mst_role(code, name) VALUES ('user', 'User'), ('analyst', 'Analyst'), ('admin', 'Admin'), ('super_admin', 'Super Admin')")
    op.execute("INSERT INTO mst_permission(code, description) VALUES ('account.view', 'Lihat akun sendiri')")
    op.execute("INSERT INTO cfg_role_permission(role_id, permission_id) SELECT r.id, p.id FROM mst_role r CROSS JOIN mst_permission p WHERE p.code='account.view'")
    # Akun lama menerima role biasa, tanpa pemberian hak admin otomatis.
    op.execute("INSERT INTO cfg_user_role(user_id, role_id) SELECT u.id, r.id FROM mst_user u CROSS JOIN mst_role r WHERE r.code='user'")

def downgrade():
    op.drop_table("cfg_user_role")
    op.drop_table("cfg_role_permission")
    op.drop_table("mst_permission")
    op.drop_table("mst_role")
