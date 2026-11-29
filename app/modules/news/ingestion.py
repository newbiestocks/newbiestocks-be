"""Explicit operator-triggered RSS ingestion with a shared database cooldown."""
import logging

from fastapi import HTTPException
from sqlalchemy import text

from app.db.connection import get_engine
from .rss import sync_feed
from .sources import configured_feeds

logger = logging.getLogger(__name__)


def fetch_latest(actor_id):
    feeds = configured_feeds()
    if not feeds:
        raise HTTPException(503, 'Belum ada sumber RSS aktif.')
    with get_engine().begin() as connection:
        claimed = connection.execute(text("""INSERT INTO provider_sync(provider,last_attempt,status)
            VALUES ('news.manual',now(),'running')
            ON CONFLICT(provider) DO UPDATE SET last_attempt=now(),status='running'
            WHERE provider_sync.last_attempt < now() - interval '5 minutes'
            RETURNING provider""")).first()
    if not claimed:
        raise HTTPException(429, 'Pengambilan berita masih berjalan atau baru dilakukan. Tunggu 5 menit.')
    results = []
    try:
        for feed in feeds:
            try:
                inserted, valid, provider = sync_feed(feed)
                results.append({'provider': provider, 'inserted': inserted, 'valid': valid, 'status': 'ok'})
            except Exception:
                # Never expose provider response bodies, SQL or connection details.
                results.append({'provider': 'rss', 'inserted': 0, 'valid': 0, 'status': 'failed'})
        succeeded = sum(item['status'] == 'ok' for item in results)
        return_value = {'inserted': sum(item['inserted'] for item in results),
                        'successful_sources': succeeded, 'failed_sources': len(results) - succeeded,
                        'sources': results}
    finally:
        success = any(item['status'] == 'ok' for item in results)
        with get_engine().begin() as connection:
            connection.execute(text("""UPDATE provider_sync SET status=:status,
                last_success=CASE WHEN :success THEN now() ELSE last_success END
                WHERE provider='news.manual'"""), {'status': 'ok' if success else 'failed', 'success': success})
    logger.info('Manual RSS ingestion actor_id=%s successful_sources=%s', actor_id, succeeded)
    if not succeeded:
        raise HTTPException(503, 'Semua sumber berita gagal diambil. Berita tersimpan tetap tersedia.')
    return return_value
