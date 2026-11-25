"""Kalender peristiwa dengan sumber dan waktu yang jelas."""
from alembic import op
import sqlalchemy as sa

revision = '014_calendar'
down_revision = '013_admin_status'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('calendar_event', sa.Column('id',sa.BigInteger(),sa.Identity(),primary_key=True), sa.Column('title',sa.String(200),nullable=False), sa.Column('region',sa.String(80),nullable=False), sa.Column('scheduled_at',sa.DateTime(timezone=True),nullable=False), sa.Column('importance',sa.String(10),nullable=False), sa.Column('source',sa.String(100),nullable=False), sa.Column('source_url',sa.String(2048),nullable=False), sa.Column('fetched_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()), sa.CheckConstraint("importance IN ('low','medium','high')",name='ck_calendar_importance'), sa.UniqueConstraint('source_url','scheduled_at','title',name='uq_calendar_source_event'))
    op.create_index('ix_calendar_scheduled','calendar_event',['scheduled_at','id'])

def downgrade():
    op.drop_table('calendar_event')
