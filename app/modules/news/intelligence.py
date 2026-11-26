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
    normalized = (title or "").casefold()
    tokens = set(TOKEN_RE.findall(normalized))
    matches = []
    for issuer in issuers:
        symbol = str(issuer.get("symbol") or "").upper()
        name = " ".join(str(issuer.get("issuer_name") or "").split())
        symbol_match = bool(symbol and symbol.casefold() in tokens)
        name_match = bool(name and len(name) >= 6 and name.casefold() in normalized)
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
        item["tagging_method"] = "issuer_master_exact_v1"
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
