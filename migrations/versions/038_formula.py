"""Named read-only SQL formulas, seeded with Market Intelligence signals."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '038_formula'
down_revision = '037_shared_bei_history'
branch_labels = None
depends_on = None

SIGNALS_SQL = "WITH ranked AS (\n            SELECT symbol,signal_date,target_date,source,market_date,source_timestamp,\n                signal,score,NULL::numeric AS confidence,data_status,rationale,risk_notes,created_at,\n                row_number() OVER (\n                    PARTITION BY symbol\n                    ORDER BY market_date DESC NULLS LAST,\n                        CASE source WHEN 'bei.public.eod' THEN 1 WHEN 'api.co.id' THEN 2 WHEN 'yahoo.finance' THEN 3 ELSE 4 END,\n                        created_at DESC\n                ) AS source_rank\n            FROM (SELECT * FROM market_signal_current UNION ALL SELECT * FROM market_signal WHERE NOT :latest) stored\n            WHERE (:latest OR signal_date=:signal_date)\n              AND (CAST(:source AS text) IS NULL OR source=:source)\n              AND (CAST(:symbol AS text) IS NULL OR symbol=:symbol)\n        )\n        SELECT r.symbol,r.signal_date,r.target_date,r.source,r.market_date,r.source_timestamp,\n            r.signal,r.score,r.confidence,r.data_status,r.rationale,r.risk_notes,r.created_at,\n            u.issuer_name,u.listing_board,u.listing_date,u.listed_shares\n        FROM ranked r\n        LEFT JOIN idx_issuer_universe u ON u.symbol=r.symbol\n        WHERE r.source_rank=1\n          AND (CAST(:signal AS text) IS NULL OR r.signal=:signal)\n        ORDER BY CASE r.signal WHEN 'BUY' THEN 1 WHEN 'HOLD' THEN 2 WHEN 'SELL' THEN 3 ELSE 4 END,\n            r.score DESC NULLS LAST,r.symbol"


def upgrade():
    op.create_table('formula',
        sa.Column('name', sa.String(100), primary_key=True),
        sa.Column('sql_text', sa.Text(), nullable=False),
        sa.Column('scope', sa.String(30), nullable=False, server_default='shared_market'),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('history', postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_by', sa.Text(), nullable=False, server_default=sa.text('session_user')),
        sa.CheckConstraint("scope='shared_market'", name='ck_formula_scope'),
        sa.CheckConstraint('version>0', name='ck_formula_version'),
        sa.CheckConstraint("jsonb_typeof(history)='array'", name='ck_formula_history'))
    op.execute("""CREATE FUNCTION audit_formula_change() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF TG_OP='DELETE' THEN
                RAISE EXCEPTION 'Disable formula instead of deleting its audit history';
            END IF;
            IF NEW.name <> OLD.name OR NEW.scope <> OLD.scope THEN
                RAISE EXCEPTION 'Formula name and scope are immutable';
            END IF;
            NEW.version := OLD.version+1;
            NEW.updated_at := clock_timestamp();
            NEW.updated_by := session_user;
            NEW.history := OLD.history || jsonb_build_array(jsonb_build_object(
                'version',OLD.version,'sql_text',OLD.sql_text,'enabled',OLD.enabled,
                'updated_at',OLD.updated_at,'updated_by',OLD.updated_by));
            RETURN NEW;
        END $$""")
    op.execute('CREATE TRIGGER formula_audit BEFORE UPDATE OR DELETE ON formula FOR EACH ROW EXECUTE FUNCTION audit_formula_change()')
    op.get_bind().execute(sa.text('INSERT INTO formula(name,sql_text) VALUES (:name,:sql)'), {'name':'market.signals','sql':SIGNALS_SQL})


def downgrade():
    changed = op.get_bind().execute(sa.text("SELECT EXISTS(SELECT 1 FROM formula WHERE version>1 OR name <> 'market.signals')")).scalar_one()
    if changed:
        raise RuntimeError('Export and review customized formulas before downgrade')
    op.drop_table('formula')
    op.execute('DROP FUNCTION audit_formula_change()')
