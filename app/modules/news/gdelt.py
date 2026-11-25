"""Adapter GDELT DOC: judul dan tautan saja, tidak mengunduh isi artikel."""
import json
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit
import httpx

URL = 'https://api.gdeltproject.org/api/v2/doc/doc'
MAX_BYTES = 2 * 1024 * 1024

def parse_articles(payload):
    if not isinstance(payload, dict) or not isinstance(payload.get('articles'), list):
        raise ValueError('Format respons provider tidak dikenali')
    output = []
    for item in payload['articles'][:50]:
        if not isinstance(item, dict): continue
        try:
            url = item['url'].strip()
            title = ' '.join(item['title'].split())
            parsed = urlsplit(url)
            seen = datetime.strptime(item['seendate'], '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)
            if any(char.isspace() or ord(char) < 32 for char in url) or parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username is not None or parsed.password is not None or len(url) > 2048 or not title or len(parsed.hostname) > 255:
                continue
            output.append({'url': url, 'title': title[:300], 'publisher': parsed.hostname, 'language': str(item.get('language') or '')[:50], 'source_country': str(item.get('sourcecountry') or '')[:100], 'source_seen_at': seen})
        except (KeyError, ValueError, TypeError, AttributeError):
            continue  # Baris malformed tidak boleh merusak histori yang sudah ada.
    return output

def fetch_articles(query, transport=None):
    if not 2 <= len(query.strip()) <= 200:
        raise ValueError('Query harus 2?200 karakter')
    deadline = time.monotonic() + 20
    payload = bytearray()
    with httpx.Client(timeout=12, follow_redirects=False, transport=transport, headers={'User-Agent': 'newbiestocks/0.1 (GDELT DOC client)'}) as client:
        with client.stream('GET', URL, params={'query': query.strip(), 'mode': 'ArtList', 'format': 'json', 'maxrecords': 50, 'timespan': '24h', 'sort': 'DateDesc'}) as response:
            response.raise_for_status()
            for chunk in response.iter_bytes():
                payload.extend(chunk)
                if len(payload) > MAX_BYTES or time.monotonic() > deadline:
                    raise ValueError('Respons provider terlalu besar atau terlalu lambat')
    return parse_articles(json.loads(payload))
