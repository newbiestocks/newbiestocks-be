"""Review filing scope and comparability for parsed XBRL documents; local/read-only."""
import argparse
from collections import defaultdict
from datetime import date, datetime
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

MAX_FILES = 5000
MAX_JSON_BYTES = 250 * 1024 * 1024
ALLOWED_SCOPE = {"consolidated", "standalone"}
ALLOWED_TYPE = {"annual", "interim", "quarterly", "semiannual", "other"}
ALLOWED_AUDIT = {"audited", "reviewed", "unaudited", "unknown"}
ALLOWED_RESTATEMENT = {"original", "restated", "unknown"}


def read_json(path):
    size = path.stat().st_size
    if size <= 0 or size > MAX_JSON_BYTES:
        raise ValueError(f"{path}: ukuran JSON tidak valid atau melebihi batas")
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def parse_date(value, field):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} harus YYYY-MM-DD") from None


def parse_timestamp(value, field):
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise ValueError(f"{field} harus ISO-8601") from None
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError(f"{field} wajib memiliki timezone")
    return result


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_manifest_row(row, doc):
    issues = []
    symbol = str(doc.get("symbol") or "").strip().upper()
    if not symbol or len(symbol) > 16 or not all(ch.isalnum() or ch in ".^-" for ch in symbol):
        issues.append("invalid_or_missing_issuer_symbol")
    if not doc.get("filing_ref"):
        issues.append("filing_reference_missing")
    if not doc.get("taxonomy_version"):
        issues.append("taxonomy_version_missing")
    required = (
        "file_sha256", "filing_type", "period_start", "period_end",
        "audit_status", "restatement_status", "evidence_ref",
    )
    for field in required:
        if not row.get(field):
            issues.append(f"manifest_{field}_required")
    if row.get("file_sha256") != doc.get("sha256"):
        issues.append("manifest_sha256_does_not_match_parsed_document")
    if row.get("filing_type") not in ALLOWED_TYPE:
        issues.append("invalid_filing_type")
    if row.get("audit_status") not in ALLOWED_AUDIT:
        issues.append("invalid_audit_status")
    if row.get("restatement_status") not in ALLOWED_RESTATEMENT:
        issues.append("invalid_restatement_status")
    try:
        start = parse_date(row.get("period_start"), "period_start")
        end = parse_date(row.get("period_end"), "period_end")
        if end < start:
            issues.append("period_end_before_period_start")
    except ValueError:
        start = end = None
        issues.append("invalid_reporting_period")
    try:
        published = parse_timestamp(doc.get("available_at"), "available_at")
        fetched = parse_timestamp(doc.get("fetched_at"), "fetched_at")
        if published > fetched:
            issues.append("available_at_after_fetched_at")
    except ValueError:
        issues.append("invalid_document_timestamp")
    url = urlsplit(str(doc.get("source_url") or ""))
    if url.scheme != "https" or not url.hostname:
        issues.append("source_url_must_be_https_for_reviewed_filing")
    if doc.get("report_scope") not in ALLOWED_SCOPE:
        issues.append("report_scope_unknown_or_invalid")
    if doc.get("entry_point") in (None, "", "unknown"):
        issues.append("taxonomy_entry_point_unknown")
    if not doc.get("taxonomy_version"):
        issues.append("taxonomy_version_missing")
    if not row.get("evidence_ref"):
        issues.append("filing_metadata_evidence_required")
    if row.get("issuer_classification_source") and not row.get("issuer_classification_effective_from"):
        issues.append("issuer_classification_effective_date_required")
    if row.get("issuer_classification_effective_from"):
        try:
            parse_date(row["issuer_classification_effective_from"], "issuer_classification_effective_from")
        except ValueError:
            issues.append("invalid_issuer_classification_effective_date")
    if doc.get("status") != "parsed_unmapped":
        issues.append("document_not_in_expected_parsed_unmapped_state")
    return issues, start, end


def review(directory, manifest_path):
    manifest = read_json(manifest_path)
    rows = manifest.get("filings")
    if not isinstance(rows, list):
        raise ValueError("manifest.filings harus berupa array")
    if len(rows) > MAX_FILES:
        raise ValueError("manifest melebihi batas 5000 filing")
    by_hash = {}
    for row in rows:
        if not isinstance(row, dict) or not row.get("file_sha256"):
            raise ValueError("setiap filing manifest harus memiliki file_sha256")
        if row["file_sha256"] in by_hash:
            raise ValueError("file_sha256 duplikat di manifest")
        by_hash[row["file_sha256"]] = row

    files = sorted(directory.glob("*.json"))
    if not files:
        raise ValueError("direktori tidak memiliki parsed XBRL JSON")
    if len(files) > MAX_FILES:
        raise ValueError("jumlah parsed JSON melebihi batas 5000")

    reviewed, issues_out = [], []
    groups = defaultdict(list)
    used_hashes = set()
    for path in files:
        payload = read_json(path)
        doc = payload.get("document") or {}
        extraction = payload.get("extraction") or {}
        digest = doc.get("sha256")
        if not digest:
            issues_out.append({"file": path.name, "issues": ["document_sha256_missing"]})
            continue
        row = by_hash.get(digest)
        if row is None:
            issues_out.append({"file": path.name, "sha256": digest, "issues": ["filing_manifest_record_missing"]})
            continue
        used_hashes.add(digest)
        issues, start, end = validate_manifest_row(row, doc)
        fact_count = extraction.get("fact_count")
        if not isinstance(fact_count, int) or fact_count <= 0:
            issues.append("invalid_fact_count")
        contexts = []
        for fact in extraction.get("facts") or []:
            context = fact.get("context")
            if isinstance(context, dict):
                contexts.append(context)
        period_kinds = sorted({c.get("period_kind") or "unknown" for c in contexts})
        entity_ids = sorted({c.get("entity_identifier") for c in contexts if c.get("entity_identifier")})
        if len(entity_ids) > 1:
            issues.append("multiple_entity_identifiers_in_document")
        if doc.get("report_scope") == "consolidated" and not row.get("consolidation_scope_evidence"):
            issues.append("consolidated_scope_evidence_missing")
        if doc.get("report_scope") == "standalone" and not row.get("standalone_scope_evidence"):
            issues.append("standalone_scope_evidence_missing")
        if row.get("restatement_status") == "restated" and not row.get("restates_filing_ref"):
            issues.append("restated_filing_reference_required")
        item = {
            "file": path.name,
            "sha256": digest,
            "symbol": doc.get("symbol"),
            "filing_ref": doc.get("filing_ref"),
            "filing_type": row.get("filing_type"),
            "period_start": row.get("period_start"),
            "period_end": row.get("period_end"),
            "report_scope": doc.get("report_scope"),
            "audit_status": row.get("audit_status"),
            "restatement_status": row.get("restatement_status"),
            "taxonomy_version": doc.get("taxonomy_version"),
            "entry_point": doc.get("entry_point"),
            "available_at": doc.get("available_at"),
            "fact_count": fact_count,
            "context_period_kinds": period_kinds,
            "entity_identifiers": entity_ids,
            "status": "needs_review" if not issues else "blocked",
            "issues": issues,
            "runtime_eligible": False,
        }
        reviewed.append(item)
        if issues:
            issues_out.append({"file": path.name, "sha256": digest, "issues": issues})
        if not issues:
            key = (
                item["symbol"], item["period_start"], item["period_end"],
                item["report_scope"], item["taxonomy_version"], item["entry_point"],
            )
            groups[key].append(item)

    unused = sorted(set(by_hash) - used_hashes)
    comparison_groups = []
    for key, items in groups.items():
        comparison_groups.append({
            "symbol": key[0],
            "period_start": key[1],
            "period_end": key[2],
            "report_scope": key[3],
            "taxonomy_version": key[4],
            "entry_point": key[5],
            "filings": [{"file": x["file"], "filing_type": x["filing_type"], "audit_status": x["audit_status"], "restatement_status": x["restatement_status"], "available_at": x["available_at"]} for x in sorted(items, key=lambda v: v["available_at"])],
            "status": "comparison_candidates_needs_human_selection" if len(items) > 1 else "single_filing_review_only",
            "automatic_preference": None,
        })

    return {
        "validation_status": "xbrl_filing_scope_review",
        "summary": {
            "parsed_files": len(files),
            "reviewed_files": len(reviewed),
            "blocked_files": sum(x["status"] == "blocked" for x in reviewed),
            "needs_review_files": sum(x["status"] == "needs_review" for x in reviewed),
            "comparison_groups": len(comparison_groups),
            "manifest_records_without_file": len(unused),
            "runtime_eligible": 0,
        },
        "filings": reviewed,
        "comparison_groups": comparison_groups,
        "manifest_records_without_file": unused,
        "policy": "No filing is automatically selected as authoritative. Consolidated/standalone, annual/interim, audited/reviewed, original/restated, taxonomy version and publication time must be reviewed before any fact mapping.",
        "limitations": [
            "The tool does not authenticate the issuer filing or manifest evidence.",
            "It does not determine which filing is legally authoritative or whether a restatement supersedes a prior filing.",
            "It does not merge annual/interim facts, calculate trailing-twelve-month values, or resolve comparative columns.",
            "Context periods are summarized for inspection; facts are not validated against every filing-period rule.",
            "All outputs remain runtime-ineligible and do not write to a database.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description="Review XBRL filing period and report scope metadata.")
    parser.add_argument("parsed_directory", type=Path)
    parser.add_argument("manifest", type=Path, help="JSON metadata manifest keyed by parser SHA-256")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = review(args.parsed_directory, args.manifest)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from None
    print(json.dumps(result["summary"], ensure_ascii=False))
    print("READ ONLY: tidak memilih filing otomatis dan tidak mengaktifkan mapping.")


if __name__ == "__main__":
    main()
