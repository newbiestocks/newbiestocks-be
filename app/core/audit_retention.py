"""Bounded cleanup of Audit Trail records older than the approved 90 days."""
import asyncio
import logging

from sqlalchemy import text
from starlette.concurrency import run_in_threadpool

from app.db.connection import get_engine

logger = logging.getLogger(__name__)
RETENTION_DAYS = 90
CHECK_INTERVAL_SECONDS = 3600
BATCH_SIZE = 1000
MAX_BATCHES = 10
LOCK_KEY = 902341002


def cleanup_expired_audit():
    """Delete at most 10,000 expired records, with a lock across app workers."""
    deleted = 0
    with get_engine().begin() as connection:
        connection.execute(text("SET LOCAL lock_timeout = '1s'"))
        connection.execute(text("SET LOCAL statement_timeout = '5s'"))
        if not connection.execute(text('SELECT pg_try_advisory_xact_lock(:key)'), {'key': LOCK_KEY}).scalar_one():
            return 0
        for _ in range(MAX_BATCHES):
            result = connection.execute(text('''
                WITH expired AS (
                    SELECT id FROM role_audit
                    WHERE created_at < CURRENT_TIMESTAMP - (:days * INTERVAL '1 day')
                    ORDER BY created_at,id LIMIT :batch FOR UPDATE SKIP LOCKED
                )
                DELETE FROM role_audit a USING expired e WHERE a.id=e.id
            '''), {'days': RETENTION_DAYS, 'batch': BATCH_SIZE})
            count = result.rowcount
            deleted += count
            if count < BATCH_SIZE:
                break
        if deleted:
            connection.execute(text('''
                INSERT INTO role_audit(actor_id,target_id,action,details)
                VALUES (NULL,NULL,'audit_retention',jsonb_build_object(
                    'category','delete','outcome','success','retention_days',CAST(:days AS integer),
                    'deleted_count',CAST(:deleted AS integer)))
            '''), {'days': RETENTION_DAYS, 'deleted': deleted})
    return deleted


async def audit_retention_loop():
    """Run at startup and hourly; cancellation stops scheduling at shutdown."""
    while True:
        try:
            deleted = await run_in_threadpool(cleanup_expired_audit)
            if deleted:
                logger.info('Audit Trail retention removed %s expired records', deleted)
        except Exception:
            # Driver errors may contain credentials; do not include exception text.
            logger.error('Audit Trail retention failed; retrying in one hour')
        await asyncio.sleep(CHECK_INTERVAL_SECONDS)
