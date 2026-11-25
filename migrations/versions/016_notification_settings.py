"""Opt-in kanal notifikasi dalam aplikasi dan jejak perubahan."""
from alembic import op
import sqlalchemy as sa

revision = '016_notification_settings'
down_revision = '015_fundamental'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('notification_setting',sa.Column('user_id',sa.BigInteger(),sa.ForeignKey('mst_user.id',ondelete='CASCADE'),primary_key=True),sa.Column('in_app_enabled',sa.Boolean(),nullable=False,server_default=sa.false()),sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()))
    op.create_table('notification_setting_audit',sa.Column('id',sa.BigInteger(),sa.Identity(),primary_key=True),sa.Column('user_id',sa.BigInteger(),sa.ForeignKey('mst_user.id',ondelete='CASCADE'),nullable=False),sa.Column('before_enabled',sa.Boolean(),nullable=False),sa.Column('after_enabled',sa.Boolean(),nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()))
    op.create_index('ix_notification_setting_audit_user','notification_setting_audit',['user_id','id'])

def downgrade():
    op.drop_table('notification_setting_audit')
    op.drop_table('notification_setting')
