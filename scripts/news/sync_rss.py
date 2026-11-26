"""Ingest public RSS/Atom headlines; stores metadata and links, not article bodies."""
import argparse
import email.utils
import hashlib
import re
import sys
from datetime import datetime, timezone
from urllib.parse import urlsplit

import httpx
from defusedxml import ElementTree
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db.connection import get_engine

MAX_BYTES = 2 * 1024 * 1024
MAX_ITEMS = 100


def local_name(tag):
    return tag.rsplit("}", 1)[-1].casefold()


def child_text(element, names):
    for child in list(element):
        if local_name(child.tag) in names:
            return (child.text or "").strip()
    return ""


def item_link(item):
    for child in list(item):
        if local_name(child.tag) == "link":
            href = child.attrib.get("href")
            if href:
                return href.strip()
            if child.text:
                return child.text.strip()
    return ""


def parse_date(value):
    if not value:
        return None
    try:
        parsed = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError, OverflowError):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def parse_feed(payload, provider):
    root = ElementTree.fromstring(payload)
    items = [node for node in root.iter() if local_name(node.tag) in ("item", "entry")]
    articles = []
    for item in items[:MAX_ITEMS]:
        title = child_text(item, {"title"})
        url = item_link(item)
        parsed = urlsplit(url)
        if not title or len(title) > 300 or parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
            continue
        date_text = child_text(item, {"pubdate", "published", "updated", "date"})
        source_seen_at = parse_date(date_text)
        # Do not invent publication time for undated or malformed headlines.
        if source_seen_at is None:
            continue
        articles.append({
            "url": url[:2048],
            "title": " ".join(title.split()),
            "publisher": (parsed.hostname or "")[:255],
            "language": "",
            "source_country": "",
            "provider": provider[:40],
            "source_seen_at": source_seen_at,
        })
    return articles


def fetch_feed(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("URL feed harus HTTPS dan tidak boleh memuat credential.")
    payload = bytearray()
    with httpx.Client(timeout=httpx.Timeout(15, connect=8), follow_redirects=False,
                      headers={"User-Agent": "NewbieStocks/0.1 (RSS headline indexer)"}) as client:
        with client.stream("GET", url) as response:
            response.raise_for_status()
            for chunk in response.iter_bytes():
                payload.extend(chunk)
                if len(payload) > MAX_BYTES:
                    raise ValueError("RSS feed melebihi batas ukuran 2 MB.")
    return bytes(payload)


def provider_for_feed(url, configured=None):
    """Stable per-host provider key so feed health is visible independently."""
    if configured:
        return configured.strip()
    hostname = (urlsplit(url).hostname or "unknown").casefold()
    slug = re.sub(r"[^a-z0-9]+", "-", hostname).strip("-")[:27] or "unknown"
    digest = hashlib.sha1(hostname.encode("utf-8")).hexdigest()[:8]
    return f"rss.{slug}.{digest}"[:40]


def store(provider, articles, success):
    with get_engine().begin() as connection:
        inserted = 0
        for article in articles:
            result = connection.execute(text("""INSERT INTO news_article
                (url,title,publisher,language,source_country,provider,source_seen_at)
                VALUES (:url,:title,:publisher,:language,:source_country,:provider,:source_seen_at)
                ON CONFLICT(url) DO NOTHING"""), article)
            inserted += result.rowcount
        connection.execute(text("""INSERT INTO provider_sync(provider,last_attempt,last_success,status)
            VALUES (:provider,now(),CASE WHEN :success THEN now() ELSE NULL END,:status)
            ON CONFLICT(provider) DO UPDATE SET last_attempt=now(),
            last_success=CASE WHEN :success THEN now() ELSE provider_sync.last_success END,
            status=:status"""), {
                "provider": provider, "success": success,
                "status": "ok" if success else "failed",
            })
    return inserted


def sync_feed(url, configured_provider=None):
    """Fetch, validate and persist one feed while preserving per-feed health."""
    provider = provider_for_feed(url, configured_provider)
    try:
        articles = parse_feed(fetch_feed(url), provider)
        inserted = store(provider, articles, True)
        return inserted, len(articles), provider
    except Exception:
        try:
            store(provider, [], False)
        except Exception:
            pass
        raise


def main():
    parser = argparse.ArgumentParser(description="Sinkronisasi headline dari RSS/Atom HTTPS publik.")
    parser.add_argument("--feed", action="append", required=True, help="URL RSS/Atom HTTPS; dapat diulang")
    parser.add_argument("--provider", help="Label sumber opsional; default dibuat stabil per host feed")
    args = parser.parse_args()
    if args.provider is not None and (len(args.provider.strip()) > 40 or not args.provider.strip()):
        parser.error("--provider harus 1–40 karakter sesuai skema database")
    total_valid = total_inserted = 0
    failures = []
    for url in args.feed:
        try:
            inserted, valid, provider = sync_feed(url, args.provider)
            total_valid += valid
            total_inserted += inserted
            print(f"{url} [{provider}]: {inserted} artikel baru; {valid} valid.")
        except (httpx.HTTPError, ValueError, OSError, ElementTree.ParseError, SQLAlchemyError) as exc:
            failures.append(url)
            print(f"{url}: gagal ({type(exc).__name__}).", file=sys.stderr)
    print(f"Selesai: {total_inserted} artikel baru dari {total_valid} headline valid; feed gagal={len(failures)}.")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
