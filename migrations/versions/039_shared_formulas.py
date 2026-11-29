"""Move shared BEI and market analysis SQL into the global formula store."""
from alembic import op
import sqlalchemy as sa

revision = '039_shared_formulas'
down_revision = '038_formula'
branch_labels = None
depends_on = None

FORMULAS = {'bei.dates': 'SELECT DISTINCT market_date FROM bei_price_history ORDER BY market_date DESC',
 'bei.history.analysis': 'SELECT '
                         'symbol,market_date,close_price,high_price,low_price,volume,source,source_timestamp,fetched_at '
                         'FROM bei_price_history WHERE (CAST(:symbol AS text) IS NULL OR symbol=:symbol)\n'
                         ' AND (CAST(:source AS text) IS NULL OR source=:source)\n'
                         ' AND (CAST(:start AS date) IS NULL OR market_date>=:start)\n'
                         ' AND (CAST(:end AS date) IS NULL OR market_date<=:end)\n'
                         ' AND (CAST(:available_by AS timestamptz) IS NULL OR fetched_at<=:available_by) '
                         'ORDER BY market_date DESC,id DESC',
 'bei.history.summary': 'SELECT '
                        'symbol,market_date,open_price,high_price,low_price,close_price,change_value,volume,transaction_value,frequency,source,source_url,fetched_at '
                        'FROM bei_price_history WHERE (CAST(:symbol AS text) IS NULL OR symbol=:symbol)\n'
                        ' AND (CAST(:source AS text) IS NULL OR source=:source)\n'
                        ' AND (CAST(:start AS date) IS NULL OR market_date>=:start)\n'
                        ' AND (CAST(:end AS date) IS NULL OR market_date<=:end)\n'
                        ' AND (CAST(:available_by AS timestamptz) IS NULL OR fetched_at<=:available_by) '
                        'ORDER BY market_date DESC,symbol',
 'bei.screener': 'WITH selected AS (\n'
                 '        SELECT COALESCE(CAST(:market_date AS date), MAX(market_date)) AS market_date\n'
                 '        FROM bei_price_history\n'
                 '      ), dates AS (\n'
                 '        SELECT DISTINCT e.market_date FROM bei_price_history e, selected s\n'
                 '        WHERE e.market_date <= s.market_date ORDER BY e.market_date DESC LIMIT 21\n'
                 '      ), stats AS (\n'
                 '        SELECT e.symbol,\n'
                 '          count(*) FILTER (WHERE e.market_date < s.market_date AND e.volume IS NOT NULL) '
                 'AS prior_volume_count,\n'
                 '          avg(e.volume) FILTER (WHERE e.market_date < s.market_date) AS avg_volume,\n'
                 '          count(*) FILTER (WHERE e.market_date < s.market_date AND e.close_price > 0) AS '
                 'prior_close_count,\n'
                 '          max(e.close_price) FILTER (WHERE e.market_date < s.market_date) AS '
                 'prior_max_close,\n'
                 '          min(e.market_date) AS first_date,\n'
                 '          (array_agg(e.close_price ORDER BY e.market_date))[1] AS first_close\n'
                 '        FROM bei_price_history e JOIN dates d USING(market_date) CROSS JOIN selected s\n'
                 '        GROUP BY e.symbol\n'
                 '      ), calculated AS (\n'
                 '        SELECT '
                 'e.symbol,e.market_date,e.close_price,e.volume,e.transaction_value,e.frequency,e.fetched_at,\n'
                 "          e.source,'historical' AS data_status,\n"
                 '          CASE WHEN e.close_price - e.change_value > 0\n'
                 '            THEN e.change_value * 100 / (e.close_price - e.change_value) END AS '
                 'change_pct,\n'
                 '          CASE WHEN st.prior_volume_count=20 AND st.avg_volume>0\n'
                 '            THEN e.volume / st.avg_volume END AS volume_ratio_20,\n'
                 '          CASE WHEN st.prior_close_count=20 AND st.first_close>0\n'
                 '            THEN (e.close_price-st.first_close)*100/st.first_close END AS return_20_pct,\n'
                 '          CASE WHEN st.prior_close_count=20 THEN e.close_price>st.prior_max_close END AS '
                 'closing_breakout_20\n'
                 '        FROM bei_price_history e JOIN selected s USING(market_date) JOIN stats st '
                 'USING(symbol)\n'
                 '        WHERE e.close_price>0\n'
                 '      )\n'
                 '      SELECT * FROM calculated\n'
                 '      WHERE (CAST(:min_price AS numeric) IS NULL OR close_price>=:min_price)\n'
                 '        AND (CAST(:max_price AS numeric) IS NULL OR close_price<=:max_price)\n'
                 '        AND (CAST(:min_change_pct AS numeric) IS NULL OR change_pct>=:min_change_pct)\n'
                 '        AND (CAST(:min_value AS numeric) IS NULL OR transaction_value>=:min_value)\n'
                 '        AND (CAST(:min_frequency AS integer) IS NULL OR frequency>=:min_frequency)\n'
                 '        AND (CAST(:min_volume_ratio AS numeric) IS NULL OR '
                 'volume_ratio_20>=:min_volume_ratio)\n'
                 '        AND (NOT :rising_20 OR return_20_pct>0)\n'
                 '        AND (NOT :closing_breakout_20 OR closing_breakout_20)\n'
                 '      ORDER BY symbol',
 'market.breadth.bei': 'WITH ranked AS (\n'
                       '                SELECT '
                       'e.symbol,e.market_date,e.close_price,e.change_value,e.fetched_at,\n'
                       '                    row_number() OVER (PARTITION BY e.symbol ORDER BY e.market_date '
                       'DESC,e.id DESC) AS rn\n'
                       '                FROM bei_price_history e\n'
                       '                JOIN idx_issuer_universe u ON u.symbol=e.symbol AND '
                       'u.is_active=TRUE\n'
                       '                WHERE e.source=:source AND e.close_price > 0\n'
                       '                  AND e.market_date <= :as_of\n'
                       "                  AND e.market_date >= CAST(:as_of AS date) - INTERVAL '5 days'\n"
                       '                  AND e.fetched_at <= :cutoff\n'
                       '            )\n'
                       '            SELECT l.symbol,l.market_date,l.close_price,l.fetched_at,\n'
                       '                CASE WHEN l.change_value IS NOT NULL AND '
                       'l.close_price-l.change_value > 0\n'
                       '                     THEN l.close_price-l.change_value ELSE NULL END AS '
                       'previous_close,\n'
                       '                NULL::numeric AS sma_20,NULL::numeric AS '
                       'sma_50,c.sector_code,c.sector_name\n'
                       '            FROM ranked l\n'
                       '            LEFT JOIN LATERAL (\n'
                       '                SELECT sector_code,sector_name FROM issuer_classification\n'
                       "                WHERE symbol=l.symbol AND classification_system='IDX-IC'\n"
                       "                  AND review_status='approved' AND available_at <= :cutoff\n"
                       '                  AND effective_from <= l.market_date\n'
                       '                  AND (effective_to IS NULL OR effective_to >= l.market_date)\n'
                       '                ORDER BY effective_from DESC,reviewed_at DESC,id DESC LIMIT 1\n'
                       '            ) c ON TRUE\n'
                       '            WHERE l.rn=1 ORDER BY l.symbol',
 'market.breadth.legacy': 'WITH ranked AS (\n'
                          '            SELECT '
                          'mc.symbol,mc.market_date,mc.close_price,mc.source_timestamp,mc.fetched_at,\n'
                          '                row_number() OVER (PARTITION BY mc.symbol ORDER BY mc.market_date '
                          'DESC,mc.id DESC) AS rn\n'
                          '            FROM market_close mc\n'
                          '            JOIN idx_issuer_universe u ON u.symbol=mc.symbol AND '
                          'u.is_active=TRUE\n'
                          '            WHERE mc.source=:source\n'
                          '              AND mc.market_date <= :as_of\n'
                          "              AND mc.market_date >= CAST(:as_of AS date) - INTERVAL '5 days'\n"
                          '              AND mc.source_timestamp <= :cutoff\n'
                          '              AND mc.fetched_at <= :cutoff\n'
                          '        ), latest AS (\n'
                          '            SELECT * FROM ranked WHERE rn=1\n'
                          '        ), previous AS (\n'
                          '            SELECT * FROM ranked WHERE rn=2\n'
                          '        )\n'
                          '        SELECT l.symbol,l.market_date,l.close_price,p.close_price AS '
                          'previous_close,\n'
                          '               mi.sma_20,mi.sma_50,c.sector_code,c.sector_name\n'
                          '        FROM latest l\n'
                          '        LEFT JOIN previous p ON p.symbol=l.symbol\n'
                          '        LEFT JOIN market_indicator mi ON mi.symbol=l.symbol AND '
                          'mi.source=:source\n'
                          '            AND mi.market_date=l.market_date AND mi.fetched_at <= :cutoff\n'
                          '            AND mi.calculated_at <= :cutoff\n'
                          '        LEFT JOIN LATERAL (\n'
                          '            SELECT sector_code,sector_name FROM issuer_classification\n'
                          "            WHERE symbol=l.symbol AND classification_system='IDX-IC'\n"
                          "              AND review_status='approved' AND available_at <= :cutoff\n"
                          '              AND effective_from <= l.market_date\n'
                          '              AND (effective_to IS NULL OR effective_to >= l.market_date)\n'
                          '            ORDER BY effective_from DESC,reviewed_at DESC,id DESC LIMIT 1\n'
                          '        ) c ON TRUE\n'
                          '        ORDER BY l.symbol',
 'market.coverage.sources': 'SELECT mc.source,\n'
                            '            count(DISTINCT mc.symbol) AS covered_symbols,\n'
                            '            max(mc.market_date) AS latest_market_date,\n'
                            '            max(mc.fetched_at) AS latest_fetched_at\n'
                            '            FROM (SELECT symbol, source, market_date, fetched_at FROM '
                            'market_close WHERE (CAST(:source AS text) IS NULL OR source=:source)\n'
                            '                  UNION ALL SELECT symbol, source, market_date, fetched_at FROM '
                            'bei_price_history WHERE close_price > 0 AND (CAST(:source AS text) IS NULL OR '
                            'source=:source)) mc\n'
                            '            JOIN idx_issuer_universe u ON u.symbol=mc.symbol AND '
                            'u.is_active=TRUE\n'
                            '            GROUP BY mc.source\n'
                            '            ORDER BY mc.source',
 'market.coverage.totals': 'WITH latest_signal AS (\n'
                           '            SELECT symbol,signal,data_status,\n'
                           '                row_number() OVER (\n'
                           '                    PARTITION BY symbol\n'
                           '                    ORDER BY signal_date DESC,market_date DESC NULLS LAST,\n'
                           "                        CASE source WHEN 'bei.public.eod' THEN 1 WHEN "
                           "'api.co.id' THEN 2 WHEN 'yahoo.finance' THEN 3 ELSE 4 END,\n"
                           '                        created_at DESC\n'
                           '                ) AS source_rank\n'
                           '            FROM (SELECT * FROM market_signal_current UNION ALL SELECT * FROM '
                           'market_signal) stored\n'
                           '            WHERE signal_date <= :signal_date AND (CAST(:source AS text) IS NULL '
                           'OR source=:source)\n'
                           '        ), latest_price AS (\n'
                           '            SELECT symbol,max(market_date) AS latest_market_date\n'
                           '            FROM (SELECT symbol, market_date FROM market_close WHERE '
                           '(CAST(:source AS text) IS NULL OR source=:source)\n'
                           '                  UNION ALL SELECT symbol, market_date FROM bei_price_history '
                           'WHERE close_price > 0 AND (CAST(:source AS text) IS NULL OR source=:source)) '
                           'prices\n'
                           '            GROUP BY symbol\n'
                           '        )\n'
                           '        SELECT\n'
                           '            count(DISTINCT u.symbol) AS universe_total,\n'
                           '            max(u.imported_at) AS universe_imported_at,\n'
                           '            max(u.source_url) AS universe_source_url,\n'
                           '            count(DISTINCT lp.symbol) AS price_covered_symbols,\n'
                           '            count(DISTINCT lp.symbol) FILTER (\n'
                           '                WHERE lp.latest_market_date <= CAST(:signal_date AS date)\n'
                           '                  AND lp.latest_market_date >= CAST(:signal_date AS date) - '
                           "INTERVAL '5 days'\n"
                           '            ) AS fresh_price_symbols,\n'
                           '            count(DISTINCT lp.symbol) FILTER (\n'
                           '                WHERE lp.latest_market_date > CAST(:signal_date AS date)\n'
                           '            ) AS future_price_symbols,\n'
                           '            count(DISTINCT lp.symbol) FILTER (\n'
                           '                WHERE lp.latest_market_date < CAST(:signal_date AS date) - '
                           "INTERVAL '5 days'\n"
                           '            ) AS stale_price_symbols,\n'
                           '            count(DISTINCT ls.symbol) AS signal_covered_symbols,\n'
                           "            count(DISTINCT ls.symbol) FILTER (WHERE ls.signal='BUY') AS "
                           'buy_signal_symbols,\n'
                           "            count(DISTINCT ls.symbol) FILTER (WHERE ls.signal='HOLD') AS "
                           'hold_signal_symbols,\n'
                           "            count(DISTINCT ls.symbol) FILTER (WHERE ls.signal='SELL') AS "
                           'sell_signal_symbols,\n'
                           "            count(DISTINCT ls.symbol) FILTER (WHERE ls.data_status='validated' "
                           "AND ls.signal <> 'NO SIGNAL') AS valid_signal_symbols,\n"
                           "            count(DISTINCT ls.symbol) FILTER (WHERE ls.signal='NO SIGNAL') AS "
                           'no_signal_symbols\n'
                           '        FROM idx_issuer_universe u\n'
                           '        LEFT JOIN latest_price lp ON lp.symbol=u.symbol\n'
                           '        LEFT JOIN latest_signal ls ON ls.symbol=u.symbol AND ls.source_rank=1\n'
                           '        WHERE u.is_active=TRUE',
 'market.universe': 'SELECT count(*) AS universe_total FROM idx_issuer_universe WHERE is_active=TRUE'}


def upgrade():
    for name, sql in FORMULAS.items():
        op.get_bind().execute(sa.text('INSERT INTO formula(name,sql_text) VALUES (:name,:sql)'), {'name':name,'sql':sql})


def downgrade():
    bind = op.get_bind()
    bind.execute(sa.text("SET LOCAL lock_timeout='5s'"))
    bind.execute(sa.text('LOCK TABLE formula IN ACCESS EXCLUSIVE MODE'))
    for name in FORMULAS:
        changed = bind.execute(sa.text('SELECT version>1 FROM formula WHERE name=:name'), {'name':name}).scalar_one_or_none()
        if changed:
            raise RuntimeError('Export customized formulas before downgrade')
    op.execute('ALTER TABLE formula DISABLE TRIGGER formula_audit')
    for name in FORMULAS:
        bind.execute(sa.text('DELETE FROM formula WHERE name=:name'), {'name':name})
    op.execute('ALTER TABLE formula ENABLE TRIGGER formula_audit')
