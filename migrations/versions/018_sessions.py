"""Identitas acak untuk pengelolaan sesi tanpa mengekspos token."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = '018_sessions'
down_revision = '017_model_registry'
branch_labels = None
depends_on = None

def upgrade():
    # PostgreSQL membuat UUID acak untuk sesi lama dan baru.
    op.add_column('trx_user_session', sa.Column('session_id', UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=True))
    op.execute('UPDATE trx_user_session SET session_id=gen_random_uuid() WHERE session_id IS NULL')
    op.alter_column('trx_user_session','session_id',nullable=False)
    op.create_unique_constraint('uq_user_session_id','trx_user_session',['session_id'])

def downgrade():
    op.drop_constraint('uq_user_session_id','trx_user_session',type_='unique')
    op.drop_column('trx_user_session','session_id')
