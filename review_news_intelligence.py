"""Offline news normalization and explainable sentiment candidates.

Consumes locally collected article metadata. It never fetches URLs, scrapes sites,
infers issuer identity from fuzzy matches, or emits production trading signals.
"""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlparse
import json
import re

MAX_BYTES = 100 * 1024 * 1024
MAX_ARTICLES = 100_000
WORD_RE = re.compile(r"[a-zA-Z][a-zA-Z'-]{2,}")
DEFAULT_LEXICON = {
    "positive": ["profit", "growth", "surge", "record", "upgrade", "dividend",
                 "laba", "tumbuh", "naik", "untung", "ekspansi", "kontrak",
                 "positif", "rebound", "buyback"],
    "negative": ["loss", "decline", "drop", "fraud", "default", "downgrade",
                 "rugi", "turun", "anjlok", "gagal", "sanksi", "utang",
                 "negatif", "resign", "delisting"],
}
EVENT_TERMS = {
    "financial_results": ["laba", "rugi", "profit", "loss", "pendapatan", "revenue", "kinerja"],
    "corporate_action": ["dividen", "dividend", "buyback", "rights issue", "stock split"],
    "regulatory": ["ojk", "idx", "bei", "regulator", "sanksi", "regulasi"],
    "management": ["direktur", "komisaris", "ceo", "resign", "pengunduran"],
    "macro": ["inflasi", "suku bunga", "rupiah", "fed", "bi rate", "ihsg"],
    "operations": ["pabrik", "kontrak", "ekspansi", "produksi", "operasional"],
}


def read_json(path, label):
    size = path.stat().st_size
    if size <= 0 or size > MAX_BYTES:
        raise ValueError(f"{label}: file kosong atau lebih dari 100 MiB")
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def parse_time(value, label):
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise ValueError(f"{label} harus ISO-8601") from None
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError(f"{label} wajib timezone-aware")
    return result.astimezone(timezone.utc)


def normalize_url(value):
    parsed = urlparse(str(value or ""))
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        return None
    host = parsed.hostname.lower().rstrip(".")
    path = re.sub(r"/+", "/", parsed.path or "/").rstrip("/")
    return f"https://{host}{path}"


def load_sources(payload):
    if payload.get("schema_version") != 1 or not isinstance(payload.get("sources"), list):
        raise ValueError("source registry schema_version=1 dan sources[] wajib")
    sources = {}
    for row in payload["sources"]:
        source_id = row.get("source_id")
        if not source_id or source_id in sources:
            raise ValueError("source_id kosong atau duplikat")
        if row.get("review_status") != "approved" or not row.get("reviewer") or not row.get("evidence"):
            continue
        domains = {str(x).lower().rstrip(".") for x in row.get("allowed_domains", [])}
        if not domains:
            continue
        sources[source_id] = {**row, "_domains": domains}
    return sources


def load_issuers(payload):
    if payload.get("schema_version") != 1 or not isinstance(payload.get("issuers"), list):
        raise ValueError("issuer alias registry schema_version=1 dan issuers[] wajib")
    result = {}
    for row in payload["issuers"]:
        symbol = str(row.get("symbol") or "").upper()
        if not symbol or symbol in result:
            raise ValueError("issuer symbol kosong/duplikat")
        if row.get("review_status") != "approved" or not row.get("evidence") or not row.get("reviewer"):
            continue
        aliases = {str(x).strip().casefold() for x in row.get("aliases", []) if str(x).strip()}
        if not aliases:
            continue
        result[symbol] = {"aliases": aliases, "sector_profile": row.get("sector_profile"),
                          "evidence": row["evidence"]}
    return result


def article_sentiment(text, lexicon):
    tokens = [x.casefold() for x in WORD_RE.findall(text)]
    positive = {x.casefold() for x in lexicon["positive"]}
    negative = {x.casefold() for x in lexicon["negative"]}
    pos_hits = [x for x in tokens if x in positive]
    neg_hits = [x for x in tokens if x in negative]
    total = len(pos_hits) + len(neg_hits)
    score = 0.0 if total == 0 else (len(pos_hits) - len(neg_hits)) / total
    label = "positive" if score > 0.15 else "negative" if score < -0.15 else "neutral_or_mixed"
    return {"score": round(score, 4), "label": label,
            "positive_terms": sorted(set(pos_hits)), "negative_terms": sorted(set(neg_hits)),
            "matched_term_count": total, "method": "transparent_keyword_lexicon_v1"}


def classify_events(text):
    lower = text.casefold()
    return sorted(name for name, terms in EVENT_TERMS.items()
                  if any(term in lower for term in terms))


def identify_issuers(text, issuers):
    # Exact alias matching with word boundaries; never fuzzy-match company names.
    lower = text.casefold()
    found = []
    for symbol, item in issuers.items():
        for alias in sorted(item["aliases"], key=len, reverse=True):
            pattern = r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])"
            if re.search(pattern, lower):
                found.append({"symbol": symbol, "matched_alias": alias,
                              "sector_profile": item["sector_profile"],
                              "alias_evidence": item["evidence"]})
                break
    return found


def process(payload, sources, issuers, as_of, lexicon):
    if payload.get("schema_version") != 1 or not isinstance(payload.get("articles"), list):
        raise ValueError("article payload schema_version=1 dan articles[] wajib")
    articles = payload["articles"]
    if len(articles) > MAX_ARTICLES:
        raise ValueError("jumlah artikel melebihi 100000")
    seen_urls, seen_hashes, output, issues = set(), set(), [], []
    for index, article in enumerate(articles):
        article_id = article.get("article_id")
        source = sources.get(article.get("source_id"))
        if not source:
            issues.append({"article_id": article_id, "issue": "source_not_approved"})
            continue
        url = normalize_url(article.get("url"))
        if not url:
            issues.append({"article_id": article_id, "issue": "invalid_https_article_url"})
            continue
        host = urlparse(url).hostname
        if not any(host == domain or host.endswith("." + domain) for domain in source["_domains"]):
            issues.append({"article_id": article_id, "issue": "article_domain_not_allowlisted"})
            continue
        title = str(article.get("title") or "").strip()
        summary = str(article.get("summary") or "").strip()
        if not article_id or not title or len(title) > 2000 or len(summary) > 20000:
            issues.append({"article_id": article_id, "issue": "missing_or_oversized_article_fields"})
            continue
        try:
            published = parse_time(article.get("published_at"), "published_at")
            fetched = parse_time(article.get("fetched_at"), "fetched_at")
        except ValueError:
            issues.append({"article_id": article_id, "issue": "invalid_article_timestamp"})
            continue
        if published > as_of or fetched > as_of or fetched < published:
            issues.append({"article_id": article_id, "issue": "article_outside_as_of_or_timestamp_order"})
            continue
        canonical = url
        content_hash = sha256((title.casefold() + "\n" + summary.casefold()).encode("utf-8")).hexdigest()
        if canonical in seen_urls or content_hash in seen_hashes:
            issues.append({"article_id": article_id, "issue": "duplicate_article_candidate"})
            continue
        seen_urls.add(canonical)
        seen_hashes.add(content_hash)
        text = title + "\n" + summary
        sentiment = article_sentiment(text, lexicon)
        matched = identify_issuers(text, issuers)
        output.append({
            "article_id": article_id, "source_id": source["source_id"],
            "source_name": source.get("source_name"), "source_evidence": source["evidence"],
            "url": canonical, "title": title, "summary": summary,
            "published_at": published.isoformat(), "fetched_at": fetched.isoformat(),
            "content_sha256": content_hash, "issuer_matches": matched,
            "event_categories": classify_events(text), "sentiment": sentiment,
            "status": "needs_human_review", "runtime_eligible": False,
            "limitations": ["Keyword sentiment is not a trained financial-language model.",
                            "Exact alias matching can miss mentions or produce ambiguous names.",
                            "No causal impact, price reaction, or trading recommendation is inferred."]
        })
    return output, issues


def main():
    parser = argparse.ArgumentParser(description="Offline news intelligence review pipeline.")
    parser.add_argument("articles", type=Path)
    parser.add_argument("source_registry", type=Path)
    parser.add_argument("issuer_aliases", type=Path)
    parser.add_argument("--as-of", required=True)
    parser.add_argument("--lexicon", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        as_of = parse_time(args.as_of, "as-of")
        lexicon = read_json(args.lexicon, "lexicon") if args.lexicon else DEFAULT_LEXICON
        if set(lexicon) != {"positive", "negative"} or not all(isinstance(lexicon[k], list) for k in lexicon):
            raise ValueError("lexicon harus memiliki positive[] dan negative[]")
        sources = load_sources(read_json(args.source_registry, "source registry"))
        issuers = load_issuers(read_json(args.issuer_aliases, "issuer aliases"))
        results, issues = process(read_json(args.articles, "articles"), sources, issuers, as_of, lexicon)
        output = {"schema_version": 1, "as_of": as_of.isoformat(),
                  "summary": {"articles_reviewed": len(results), "review_issues": len(issues),
                              "issuer_mentions": sum(len(x["issuer_matches"]) for x in results),
                              "runtime_eligible": 0},
                  "articles": results, "issues": issues,
                  "note": "Offline review only. No web requests, scraping, DB writes, or trading signals."}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from None
    print(json.dumps(output["summary"], ensure_ascii=False))
    print("READ ONLY: all articles remain needs_human_review; runtime_eligible=0.")


if __name__ == "__main__":
    main()
