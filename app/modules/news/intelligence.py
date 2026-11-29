"""Deterministic, explainable headline tagging; not a trained sentiment model."""
import re
from collections import Counter

POSITIVE = {
    "naik": 1, "menguat": 1, "melonjak": 2, "untung": 1, "laba": 1,
    "rekor": 1, "ekspansi": 1, "akuisisi": 1, "dividen": 1, "buyback": 1,
    "positif": 1, "surplus": 1, "profit": 1, "growth": 1, "upgrade": 1,
    "rally": 2, "beats": 1, "strong": 1, "outperform": 1, "approval": 1,
}
NEGATIVE = {
    "turun": -1, "melemah": -1, "anjlok": -2, "rugi": -1, "merugi": -1,
    "defisit": -1, "gagal": -1, "default": -2, "pailit": -2, "bangkrut": -2,
    "korupsi": -2, "sanksi": -1, "denda": -1, "negatif": -1, "sell": -1,
    "downgrade": -1, "misses": -1, "weak": -1, "fraud": -2, "investigation": -1,
}
TOKEN_RE = re.compile(r"[a-z0-9]+", re.IGNORECASE)


def analyze_headline(title):
    """Return a small lexicon score and its matching evidence tokens."""
    tokens = [token.casefold() for token in TOKEN_RE.findall(title or "")]
    counts = Counter(tokens)
    evidence = []
    score = 0
    for token, weight in POSITIVE.items():
        if counts[token]:
            score += weight * min(counts[token], 2)
            evidence.append(token)
    for token, weight in NEGATIVE.items():
        if counts[token]:
            score += weight * min(counts[token], 2)
            evidence.append(token)
    if not evidence:
        label = "neutral"
    elif score >= 1:
        label = "positive"
    elif score <= -1:
        label = "negative"
    else:
        label = "mixed"
    return {"sentiment": label, "sentiment_score": max(-1.0, min(1.0, score / 4.0)),
            "sentiment_method": "headline_lexicon_v1", "sentiment_evidence": sorted(evidence)}


def tag_issuers(title, issuers):
    """Match ticker tokens or sufficiently distinctive issuer names in a headline."""
    normalized = " " + " ".join(TOKEN_RE.findall((title or "").casefold())) + " "
    original = title or ''
    ticker_tokens = set(TOKEN_RE.findall(original))
    ambiguous_words = set(POSITIVE) | set(NEGATIVE) | {'aman', 'jaya', 'sini', 'cash', 'data', 'bank', 'food', 'home', 'gold', 'live', 'love', 'good', 'true', 'idea', 'area', 'city', 'land', 'deal', 'baby', 'taxi', 'wifi'}
    matches = []
    for issuer in issuers:
        symbol = str(issuer.get("symbol") or "").upper()
        name = " ".join(str(issuer.get("issuer_name") or "").split())
        symbol_match = bool(symbol and symbol in ticker_tokens)
        if symbol_match and (symbol.casefold() in ambiguous_words or original.isupper()):
            ticker = re.escape(symbol)
            structured = rf'(?<![A-Za-z0-9_])(?:\({ticker}\)|(?i:IDX|BEI):\s*{ticker}(?![A-Za-z0-9_])|\${ticker}(?![A-Za-z0-9_]))'
            context = rf'(?i:saham|emiten|ticker|kode saham)\s+{ticker}(?![A-Za-z0-9_])'
            symbol_match = bool(re.search(structured, original) or (not original.isupper() and re.search(context, original)))
        name_tokens = TOKEN_RE.findall(name.casefold())
        if name_tokens and name_tokens[0] == 'pt':
            name_tokens = name_tokens[1:]
        while name_tokens and name_tokens[-1] in {'tbk', 'persero'}:
            name_tokens.pop()
        # Names come only from the issuer master; no guessed brand abbreviations.
        canonical = ' '.join(name_tokens)
        name_match = bool(len(canonical) >= 6 and (' ' + canonical + ' ') in normalized)
        if symbol_match or name_match:
            matches.append({
                "symbol": symbol, "issuer_name": name or None,
                "match": "symbol_and_name" if symbol_match and name_match else "symbol" if symbol_match else "issuer_name",
                "sector": issuer.get("sector_name"), "sector_code": issuer.get("sector_code"),
            })
    return matches


def enrich_headlines(articles, issuers):
    output = []
    for article in articles:
        item = dict(article)
        item.update(analyze_headline(item.get("title", "")))
        item["issuer_tags"] = tag_issuers(item.get("title", ""), issuers)
        item["tagging_method"] = "issuer_master_explicit_ticker_v3"
        output.append(item)
    return output

def aggregate_issuer_sentiment(articles, symbols, lookback_days=7):
    """Aggregate unique tagged headlines by issuer without treating missing news as neutral."""
    selected = set(symbols or [])
    buckets = {}
    seen_titles = set()
    for article in articles:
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
