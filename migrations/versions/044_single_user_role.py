"""Enforce one assigned role after explicit review of legacy assignments."""
from alembic import op
import sqlalchemy as sa

revision = '044_single_user_role'
down_revision = '043_calendar_automatic'
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    connection.execute(sa.text('LOCK TABLE cfg_user_role IN ACCESS EXCLUSIVE MODE'))
    multiple = connection.execute(sa.text(
        'SELECT count(*) FROM (SELECT user_id FROM cfg_user_role '
        'GROUP BY user_id HAVING count(*) > 1) assignments'
    )).scalar_one()
    if multiple:
        raise RuntimeError(
            'Masih ada akun dengan beberapa role. Pilih satu role melalui '
            'administrasi sebelum migration 044; data tidak dihapus otomatis.'
        )
    op.create_unique_constraint('uq_cfg_user_role_user_id', 'cfg_user_role', ['user_id'])


def downgrade():
    op.drop_constraint('uq_cfg_user_role_user_id', 'cfg_user_role', type_='unique')
