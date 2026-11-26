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
    from app.modules.news.intelligence import enrich_headlines
    with get_engine().connect() as connection:
        rows = connection.execute(text("SELECT id,url,title,publisher,language,source_country,provider,source_seen_at,fetched_at FROM news_article ORDER BY source_seen_at DESC,id DESC LIMIT :limit OFFSET :offset"), {'limit': limit, 'offset': offset}).mappings().all()
        issuers = connection.execute(text("""SELECT u.symbol,u.issuer_name,c.sector_code,c.sector_name
            FROM idx_issuer_universe u
            LEFT JOIN LATERAL (
                SELECT sector_code,sector_name FROM issuer_classification c
                WHERE c.symbol=u.symbol AND c.classification_system='IDX-IC'
                  AND c.review_status='approved' AND c.available_at <= now()
                  AND c.effective_from <= CURRENT_DATE
                  AND (c.effective_to IS NULL OR c.effective_to >= CURRENT_DATE)
                ORDER BY c.effective_from DESC,c.reviewed_at DESC,c.id DESC LIMIT 1
            ) c ON TRUE
            WHERE u.is_active=TRUE""")).mappings().all()
        sync_rows = connection.execute(text("SELECT provider,last_attempt,last_success,status FROM provider_sync WHERE provider='gdelt' OR provider LIKE 'rss.%' ORDER BY provider")).mappings().all()
        sync_statuses = [dict(row) for row in sync_rows]
        gdelt_status = next((item for item in sync_statuses if item['provider'] == 'gdelt'), None)
        return enrich_headlines([dict(row) for row in rows], [dict(row) for row in issuers]), gdelt_status, sync_statuses

def load_market_news_contexts(symbols, as_of, lookback_days=7):
    """Load and aggregate recent issuer-tagged headlines in two bounded queries."""
    from datetime import datetime, time, timedelta, timezone
    from zoneinfo import ZoneInfo
    from app.modules.news.intelligence import enrich_headlines
    selected = set(symbols or [])
    if not selected:
        return {}
    days = max(1, min(int(lookback_days), 30))
    wib = ZoneInfo("Asia/Jakarta")
    start_at = datetime.combine(as_of - timedelta(days=days), time.min, tzinfo=wib).astimezone(timezone.utc)
    end_at = datetime.combine(as_of + timedelta(days=1), time.min, tzinfo=wib).astimezone(timezone.utc)
    with get_engine().connect() as connection:
        articles = connection.execute(text("""SELECT id,url,title,publisher,language,source_country,provider,
            source_seen_at,fetched_at FROM news_article
            WHERE source_seen_at >= :start_at
              AND source_seen_at < :end_at
            ORDER BY source_seen_at DESC,id DESC LIMIT 5000"""),
            {"start_at": start_at, "end_at": end_at}).mappings().all()
        issuers = connection.execute(text("""SELECT u.symbol,u.issuer_name,c.sector_code,c.sector_name
            FROM idx_issuer_universe u
            LEFT JOIN LATERAL (
                SELECT sector_code,sector_name FROM issuer_classification c
                WHERE c.symbol=u.symbol AND c.classification_system='IDX-IC'
                  AND c.review_status='approved' AND c.available_at < :end_at
                  AND c.effective_from <= :as_of
                  AND (c.effective_to IS NULL OR c.effective_to >= :as_of)
                ORDER BY c.effective_from DESC,c.reviewed_at DESC,c.id DESC LIMIT 1
            ) c ON TRUE
            WHERE u.is_active=TRUE AND u.symbol=ANY(:symbols)"""),
            {"as_of": as_of, "end_at": end_at, "symbols": list(selected)}).mappings().all()
    enriched = enrich_headlines([dict(row) for row in articles], [dict(row) for row in issuers])
    buckets = {}
    seen_titles = set()
    for article in enriched:
        normalized_title = " ".join(str(article.get("title") or "").casefold().split())
        score = article.get("sentiment_score")
        if score is None:
            continue
        for tag in article.get("issuer_tags", []):
            symbol = tag.get("symbol")
            if symbol not in selected:
                continue
            dedupe_key = (symbol, normalized_title)
            if dedupe_key in seen_titles:
                continue
            seen_titles.add(dedupe_key)
            bucket = buckets.setdefault(symbol, {"scores": [], "positive": 0, "negative": 0, "neutral": 0})
            bucket["scores"].append(float(score))
            if article.get("sentiment") in bucket:
                bucket[article["sentiment"]] += 1
    return {
        symbol: {
            "article_count": len(bucket["scores"]),
            "sentiment_score": sum(bucket["scores"]) / len(bucket["scores"]),
            "positive_count": bucket["positive"],
            "negative_count": bucket["negative"],
            "neutral_count": bucket["neutral"],
            "lookback_days": lookback_days,
        }
        for symbol, bucket in buckets.items() if bucket["scores"]
    }

