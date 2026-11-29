"""Approved news feeds; configured by operators, never supplied by HTTP clients."""
import json
from pathlib import Path
from urllib.parse import urlsplit

def configured_feeds():
    path = Path(__file__).resolve().parents[3] / 'config/news_sources.json'
    sources = json.loads(path.read_text(encoding='utf-8'))
    feeds = []
    for source in sources['rss']:
        if not source['enabled']:
            continue
        url = source['url']
        parsed = urlsplit(url)
        if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError('Konfigurasi feed harus URL HTTPS tanpa credential')
        if url not in feeds:
            feeds.append(url)
    return feeds


