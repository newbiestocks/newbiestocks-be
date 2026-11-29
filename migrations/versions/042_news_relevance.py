"""Named news reads filter relevance before pagination and context limits."""
from alembic import op
import sqlalchemy as sa

revision = '042_news_relevance'
down_revision = '041_unified_market_signal'
branch_labels = None
depends_on = None

COLUMNS = 'id,url,title,publisher,language,source_country,provider,source_seen_at,fetched_at'
PREDICATE = 'title ~* :include_pattern AND NOT (title ~* :promotion_pattern AND title ~* :retail_pattern)'
FORMULAS = {
    'news.articles': f'SELECT {COLUMNS} FROM news_article WHERE {PREDICATE} ORDER BY source_seen_at DESC,id DESC',
    'news.market-context': f'SELECT {COLUMNS} FROM news_article WHERE source_seen_at >= :start_at AND source_seen_at <= :cutoff AND fetched_at <= :cutoff AND {PREDICATE} ORDER BY source_seen_at DESC,id DESC',
}


def upgrade():
    for name, sql in FORMULAS.items():
        op.get_bind().execute(sa.text('INSERT INTO formula(name,sql_text) VALUES(:name,:sql)'), {'name':name,'sql':sql})


def downgrade():
    bind = op.get_bind()
    bind.execute(sa.text("SET LOCAL lock_timeout='5s'"))
    bind.execute(sa.text('LOCK TABLE formula IN ACCESS EXCLUSIVE MODE'))
    for name, sql in FORMULAS.items():
        row = bind.execute(sa.text('SELECT version,sql_text FROM formula WHERE name=:name'), {'name':name}).mappings().one()
        if row['version'] != 1 or row['sql_text'] != sql:
            raise RuntimeError('Export and review customized news formulas before downgrade')
    op.execute('ALTER TABLE formula DISABLE TRIGGER formula_audit')
    for name in FORMULAS:
        bind.execute(sa.text('DELETE FROM formula WHERE name=:name'), {'name':name})
    op.execute('ALTER TABLE formula ENABLE TRIGGER formula_audit')
