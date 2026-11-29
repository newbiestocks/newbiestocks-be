"""Consolidate current and archived signals without discarding either version."""
import importlib

from alembic import op
import sqlalchemy as sa

revision = '041_unified_market_signal'
down_revision = '040_remove_unused_xbrl'
branch_labels = None
depends_on = None

COLUMNS = importlib.import_module('migrations.versions.036_current_market_signal').COLUMNS
OLD_SQL = {
    'market.signals': importlib.import_module('migrations.versions.038_formula').SIGNALS_SQL,
    'market.coverage.totals': importlib.import_module('migrations.versions.039_shared_formulas').FORMULAS['market.coverage.totals'],
}
NEW_SQL = {
    'market.signals': OLD_SQL['market.signals'].replace(
        'FROM (SELECT * FROM market_signal_current UNION ALL SELECT * FROM market_signal WHERE NOT :latest) stored',
        'FROM market_signal stored').replace(
        'WHERE (:latest OR signal_date=:signal_date)',
        'WHERE (is_current OR NOT :latest) AND (:latest OR signal_date=:signal_date)'),
    'market.coverage.totals': OLD_SQL['market.coverage.totals'].replace(
        'FROM (SELECT * FROM market_signal_current UNION ALL SELECT * FROM market_signal) stored',
        'FROM market_signal stored'),
}


def guard(bind, expected):
    bind.execute(sa.text("SET LOCAL lock_timeout='5s'"))
    if not bind.execute(sa.text('SELECT pg_try_advisory_xact_lock(739284611)')).scalar_one():
        raise RuntimeError('Publication is running; retry migration during maintenance')
    bind.execute(sa.text('LOCK TABLE formula,market_signal IN ACCESS EXCLUSIVE MODE'))
    for name, sql in expected.items():
        saved = bind.execute(sa.text('SELECT sql_text FROM formula WHERE name=:name'), {'name': name}).scalar_one()
        if saved != sql:
            raise RuntimeError('Customized signal formula requires review before schema migration')
    extra = bind.execute(sa.text("SELECT name FROM formula WHERE name NOT IN ('market.signals','market.coverage.totals') AND (sql_text ILIKE '%market_signal%')")).scalars().all()
    if extra:
        raise RuntimeError('Additional signal formula dependencies require review')


def update_formulas(bind, definitions):
    # Normal UPDATE preserves the previous SQL/version through formula_audit.
    for name, sql in definitions.items():
        bind.execute(sa.text('UPDATE formula SET sql_text=:sql WHERE name=:name'), {'name': name, 'sql': sql})


def upgrade():
    bind = op.get_bind()
    guard(bind, OLD_SQL)
    bind.execute(sa.text('LOCK TABLE market_signal_current IN ACCESS EXCLUSIVE MODE'))
    before = bind.execute(sa.text('SELECT (SELECT count(*) FROM market_signal)+(SELECT count(*) FROM market_signal_current)')).scalar_one()
    op.add_column('market_signal', sa.Column('is_current', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.drop_constraint('uq_market_signal_daily_source', 'market_signal', type_='unique')
    op.create_index('uq_market_signal_archive', 'market_signal', ['symbol', 'signal_date', 'source'], unique=True, postgresql_where=sa.text('NOT is_current'))
    op.create_index('uq_market_signal_current', 'market_signal', ['symbol', 'source'], unique=True, postgresql_where=sa.text('is_current'))
    bind.execute(sa.text(f'INSERT INTO market_signal ({COLUMNS},is_current) SELECT {COLUMNS},TRUE FROM market_signal_current'))
    after = bind.execute(sa.text('SELECT count(*) FROM market_signal')).scalar_one()
    if after != before:
        raise RuntimeError('Signal merge count mismatch')
    mismatch = bind.execute(sa.text(f'SELECT EXISTS (SELECT {COLUMNS} FROM market_signal_current EXCEPT ALL SELECT {COLUMNS} FROM market_signal WHERE is_current)')).scalar_one()
    if mismatch:
        raise RuntimeError('Signal merge content mismatch')
    update_formulas(bind, NEW_SQL)
    # No CASCADE: unknown dependent views/FKs abort the whole transaction.
    op.drop_table('market_signal_current')


def downgrade():
    bind = op.get_bind()
    guard(bind, NEW_SQL)
    op.execute('CREATE TABLE market_signal_current (LIKE market_signal INCLUDING DEFAULTS INCLUDING CONSTRAINTS INCLUDING IDENTITY)')
    op.execute('ALTER TABLE market_signal_current DROP COLUMN is_current')
    op.execute('ALTER TABLE market_signal_current ADD PRIMARY KEY (id)')
    op.execute('ALTER TABLE market_signal_current ADD CONSTRAINT uq_market_signal_current_symbol_source UNIQUE(symbol,source)')
    op.execute('CREATE INDEX ix_market_signal_current_date ON market_signal_current(signal_date,source)')
    bind.execute(sa.text(f'INSERT INTO market_signal_current ({COLUMNS}) SELECT {COLUMNS} FROM market_signal WHERE is_current'))
    bind.execute(sa.text('DELETE FROM market_signal WHERE is_current'))
    op.drop_index('uq_market_signal_archive', table_name='market_signal')
    op.drop_index('uq_market_signal_current', table_name='market_signal')
    op.drop_column('market_signal', 'is_current')
    op.create_unique_constraint('uq_market_signal_daily_source', 'market_signal', ['symbol', 'signal_date', 'source'])
    update_formulas(bind, OLD_SQL)
