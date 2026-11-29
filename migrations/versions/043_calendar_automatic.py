"""Represent date-only official schedules without fabricated publication hours."""
from alembic import op
import sqlalchemy as sa

revision = '043_calendar_automatic'
down_revision = '042_news_relevance'
branch_labels = None
depends_on = None

CALENDAR_SQL = """SELECT id,title,region,scheduled_at,
    COALESCE(scheduled_date,(scheduled_at AT TIME ZONE 'Asia/Jakarta')::date) AS scheduled_date,
    CASE WHEN scheduled_at IS NULL THEN 'date' ELSE 'datetime' END AS time_precision,
    importance,source,source_url,fetched_at,
    CASE WHEN source='bi.calendar.rdg' THEN 'app_policy' ELSE 'import' END AS importance_basis
    FROM calendar_event
    WHERE (scheduled_at >= :start AND scheduled_at < :end)
       OR (scheduled_at IS NULL
           AND scheduled_date >= (CAST(:start AS timestamptz) AT TIME ZONE 'Asia/Jakarta')::date
           AND scheduled_date <= ((CAST(:end AS timestamptz) AT TIME ZONE 'Asia/Jakarta') - INTERVAL '1 microsecond')::date)
    ORDER BY COALESCE(scheduled_date,(scheduled_at AT TIME ZONE 'Asia/Jakarta')::date),scheduled_at NULLS FIRST,id"""


def upgrade():
    op.add_column('calendar_event', sa.Column('scheduled_date',sa.Date(),nullable=True))
    op.alter_column('calendar_event','scheduled_at',nullable=True)
    op.create_check_constraint('ck_calendar_has_schedule','calendar_event','scheduled_at IS NOT NULL OR scheduled_date IS NOT NULL')
    op.create_index('uq_calendar_date_source_title','calendar_event',['source_url','title'],unique=True,postgresql_where=sa.text('scheduled_at IS NULL'))
    op.create_index('ix_calendar_date_only','calendar_event',['scheduled_date','id'],postgresql_where=sa.text('scheduled_at IS NULL'))
    op.get_bind().execute(sa.text('INSERT INTO formula(name,sql_text) VALUES (:name,:sql)'),{'name':'calendar.events','sql':CALENDAR_SQL})


def downgrade():
    bind=op.get_bind()
    bind.execute(sa.text("SET LOCAL lock_timeout='5s'"))
    bind.execute(sa.text('LOCK TABLE calendar_event,formula IN ACCESS EXCLUSIVE MODE'))
    if bind.execute(sa.text('SELECT EXISTS(SELECT 1 FROM calendar_event WHERE scheduled_at IS NULL)')).scalar_one():
        raise RuntimeError('Export/review date-only schedules before downgrade; do not invent event times')
    row=bind.execute(sa.text("SELECT version,sql_text FROM formula WHERE name='calendar.events'")).mappings().one()
    if row['version']!=1 or row['sql_text']!=CALENDAR_SQL:
        raise RuntimeError('Export customized calendar formula before downgrade')
    op.execute('ALTER TABLE formula DISABLE TRIGGER formula_audit')
    bind.execute(sa.text("DELETE FROM formula WHERE name='calendar.events'"))
    op.execute('ALTER TABLE formula ENABLE TRIGGER formula_audit')
    op.drop_index('ix_calendar_date_only',table_name='calendar_event')
    op.drop_index('uq_calendar_date_source_title',table_name='calendar_event')
    op.drop_constraint('ck_calendar_has_schedule','calendar_event',type_='check')
    op.alter_column('calendar_event','scheduled_at',nullable=False)
    op.drop_column('calendar_event','scheduled_date')
