"""Pengaturan tema per pengguna dan jejak perubahan."""
from alembic import op
import sqlalchemy as sa

revision = '019_user_settings'
down_revision = '018_sessions'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('user_setting',sa.Column('user_id',sa.BigInteger(),sa.ForeignKey('mst_user.id',ondelete='CASCADE'),primary_key=True),sa.Column('theme',sa.String(10),nullable=False),sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),sa.CheckConstraint("theme IN ('light','dark')",name='ck_user_theme'))
    op.create_table('user_setting_audit',sa.Column('id',sa.BigInteger(),sa.Identity(),primary_key=True),sa.Column('user_id',sa.BigInteger(),sa.ForeignKey('mst_user.id',ondelete='CASCADE'),nullable=False),sa.Column('before_theme',sa.String(10),nullable=True),sa.Column('after_theme',sa.String(10),nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()))
    op.create_index('ix_user_setting_audit_user','user_setting_audit',['user_id','id'])
    op.execute("INSERT INTO mst_permission(code,description) VALUES ('settings.manage','Kelola pengaturan sendiri')")
    op.execute("INSERT INTO cfg_role_permission(role_id,permission_id) SELECT r.id,p.id FROM mst_role r CROSS JOIN mst_permission p WHERE p.code='settings.manage'")

def downgrade():
    op.execute("DELETE FROM mst_permission WHERE code='settings.manage'")
    op.drop_table('user_setting_audit')
    op.drop_table('user_setting')
