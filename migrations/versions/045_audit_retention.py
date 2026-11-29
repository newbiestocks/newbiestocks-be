"""Index Audit Trail timestamps for bounded retention cleanup."""
from alembic import op

revision = '045_audit_retention'
down_revision = '044_single_user_role'
branch_labels = None
depends_on = None


def upgrade():
    op.create_index('ix_role_audit_created_at', 'role_audit', ['created_at', 'id'])


def downgrade():
    op.drop_index('ix_role_audit_created_at', table_name='role_audit')
