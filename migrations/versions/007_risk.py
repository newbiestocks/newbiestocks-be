"""Hak akses kalkulator risiko."""
from alembic import op

revision = "007_risk"
down_revision = "006_notifications"
branch_labels = None
depends_on = None

def upgrade():
    op.execute("INSERT INTO mst_permission(code, description) VALUES ('risk.calculate', 'Hitung simulasi ukuran posisi')")
    op.execute("INSERT INTO cfg_role_permission(role_id, permission_id) SELECT r.id, p.id FROM mst_role r CROSS JOIN mst_permission p WHERE p.code='risk.calculate'")

def downgrade():
    op.execute("DELETE FROM mst_permission WHERE code='risk.calculate'")
