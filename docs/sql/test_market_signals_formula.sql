-- Run in PostgreSQL/pgAdmin. Reads the saved formula, writes no rows.
BEGIN READ ONLY;
SET TRANSACTION READ ONLY;
SET LOCAL statement_timeout = '8s';
DO $test$
DECLARE
    formula_sql text;
    total bigint;
    filter_signal text := NULL; -- NULL = all; or 'BUY', 'HOLD', 'SELL', 'NO SIGNAL'
BEGIN
    IF current_setting('transaction_read_only') <> 'on' THEN
        RAISE EXCEPTION 'Probe requires a READ ONLY transaction';
    END IF;
    SELECT sql_text INTO STRICT formula_sql
    FROM formula WHERE name='market.signals' AND enabled AND scope='shared_market';
    formula_sql := rtrim(btrim(formula_sql), ';');
    formula_sql := replace(formula_sql, ':signal_date', format('%L::date', (now() AT TIME ZONE 'Asia/Jakarta')::date));
    formula_sql := replace(formula_sql, ':source', quote_literal('bei.public.eod'));
    formula_sql := replace(formula_sql, ':latest', 'true');
    formula_sql := replace(formula_sql, ':signal', quote_nullable(filter_signal));
    formula_sql := replace(formula_sql, ':symbol', 'NULL');
    EXECUTE 'SELECT count(*) FROM (' || formula_sql || ') AS formula_rows' INTO total;
    RAISE NOTICE 'market.signals total=%', total;
END
$test$;
ROLLBACK;
