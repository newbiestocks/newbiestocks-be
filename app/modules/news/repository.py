"""Penyimpanan berita dan pembatasan frekuensi sinkronisasi."""
from sqlalchemy import text
from app.db.connection import get_engine

def claim_sync():
    # UPSERT atomik membatasi satu percobaan tiap 30 detik untuk seluruh proses.
    with get_engine().begin() as connection:
        row = connection.execute(text("""INSERT INTO provider_sync(provider,last_attempt,status) VALUES ('gdelt',now(),'running') ON CONFLICT(provider) DO UPDATE SET last_attempt=now(),status='running' WHERE provider_sync.last_attempt < now() - interval '30 seconds' AND (provider_sync.status <> 'running' OR provider_sync.last_attempt < now() - interval '5 minutes') RETURNING provider""")).first()
        return row is not None

def store_articles(articles):
    with get_engine().begin() as connection:
        count = 0
        for article in articles:
            result = connection.execute(text("""INSERT INTO news_article(url,title,publisher,language,source_country,provider,source_seen_at) VALUES (:url,:title,:publisher,:language,:source_country,'gdelt',:source_seen_at) ON CONFLICT(url) DO NOTHING"""), article)
            count += result.rowcount
        connection.execute(text("UPDATE provider_sync SET status='ok',last_success=now() WHERE provider='gdelt'"))
        return count

def mark_failure():
    with get_engine().begin() as connection:
        connection.execute(text("UPDATE provider_sync SET status='failed' WHERE provider='gdelt'"))

def list_articles(limit, offset):
    with get_engine().connect() as connection:
        rows = connection.execute(text("SELECT id,url,title,publisher,language,source_country,provider,source_seen_at,fetched_at FROM news_article ORDER BY source_seen_at DESC,id DESC LIMIT :limit OFFSET :offset"), {'limit': limit, 'offset': offset}).mappings().all()
        sync = connection.execute(text("SELECT provider,last_attempt,last_success,status FROM provider_sync WHERE provider='gdelt'")).mappings().first()
        return [dict(row) for row in rows], dict(sync) if sync else None
