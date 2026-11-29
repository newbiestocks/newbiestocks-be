"""Bound current BEI results by symbol/source; preserve legacy snapshots."""
from alembic import op

revision = '036_current_market_signal'
down_revision = '035_bei_source_policy'
branch_labels = None
depends_on = None
COLUMNS = 'symbol,signal_date,target_date,source,market_date,source_timestamp,signal,score,confidence,data_status,rationale,risk_notes,created_at'


def upgrade():
    op.execute('CREATE TABLE market_signal_current (LIKE market_signal INCLUDING DEFAULTS INCLUDING CONSTRAINTS INCLUDING IDENTITY)')
    op.execute('ALTER TABLE market_signal_current ADD PRIMARY KEY (id)')
    op.execute('ALTER TABLE market_signal_current ADD CONSTRAINT uq_market_signal_current_symbol_source UNIQUE (symbol,source)')
    op.execute('CREATE INDEX ix_market_signal_current_date ON market_signal_current (signal_date,source)')
    op.execute(f"INSERT INTO market_signal_current ({COLUMNS}) SELECT DISTINCT ON (symbol,source) {COLUMNS} FROM market_signal WHERE source='bei.public.eod' ORDER BY symbol,source,signal_date DESC,created_at DESC,id DESC")


def downgrade():
    # Preserve the latest values in the legacy daily schema before dropping the new table.
    op.execute(f"INSERT INTO market_signal ({COLUMNS}) SELECT {COLUMNS} FROM market_signal_current ON CONFLICT (symbol,signal_date,source) DO UPDATE SET signal=EXCLUDED.signal,score=EXCLUDED.score,confidence=EXCLUDED.confidence,data_status=EXCLUDED.data_status,rationale=EXCLUDED.rationale,risk_notes=EXCLUDED.risk_notes,market_date=EXCLUDED.market_date,source_timestamp=EXCLUDED.source_timestamp,target_date=EXCLUDED.target_date,created_at=EXCLUDED.created_at")
    op.drop_table('market_signal_current')
