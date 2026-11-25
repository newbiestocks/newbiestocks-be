"""Permission untuk status pengguna dan pembacaan audit."""
from alembic import op

revision = '013_admin_status'
down_revision = '012_backtest'
branch_labels = None
depends_on = None

def upgrade():
    op.execute("INSERT INTO mst_permission(code,description) VALUES ('user.update','Ubah status akun'), ('system.audit','Lihat audit administrasi')")
    op.execute("INSERT INTO cfg_role_permission(role_id,permission_id) SELECT r.id,p.id FROM mst_role r CROSS JOIN mst_permission p WHERE r.code='super_admin' AND p.code IN ('user.update','system.audit')")

def downgrade():
    op.execute("DELETE FROM mst_permission WHERE code IN ('user.update','system.audit')")
