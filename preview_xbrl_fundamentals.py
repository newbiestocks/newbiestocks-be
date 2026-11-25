"""Review-only bridge from parsed XBRL facts to canonical fundamental metrics."""
import argparse
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path

MAX_BYTES = 250 * 1024 * 1024
MAX_FACTS = 250_000
MAX_MAPPINGS = 20_000
MAX_OUTPUTS = 100_000

def read_json(path, label):
    size = path.stat().st_size
    if size <= 0 or size > MAX_BYTES:
        raise ValueError(f"{label}: ukuran file kosong atau melebihi batas")
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)

def as_date(value, label):
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        raise ValueError(f"{label} wajib YYYY-MM-DD") from None

def as_timestamp(value, label):
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise ValueError(f"{label} wajib ISO-8601") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{label} wajib memiliki timezone")
    return parsed.astimezone(timezone.utc)

def finite_decimal(value):
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return parsed if parsed.is_finite() else None

def taxonomy_fingerprint(concepts):
    rows = sorted((x.get("qname"), x.get("schema_file"), x.get("period_type"), x.get("balance")) for x in concepts)
    raw = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def dimensions_signature(context):
    dimensions = []
    for item in context.get("dimensions") or []:
        dimensions.append({"kind": item.get("kind"), "container": item.get("container"),
            "dimension_qname": item.get("dimension_qname"), "member_qname": item.get("member_qname"),
            "typed_member_xml": " ".join(str(item.get("typed_member_xml") or "").split())})
    dimensions.sort(key=lambda x: json.dumps(x, sort_keys=True, ensure_ascii=False))
    raw = json.dumps(dimensions, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def load_issuers(payload):
    if payload.get("schema_version") != 1 or not isinstance(payload.get("issuers"), list):
        raise ValueError("issuer classifications harus schema_version=1 dan memiliki issuers[]")
    result = {}
    for row in payload["issuers"]:
        symbol = str(row.get("symbol") or "").upper()
        if not symbol or not row.get("profile_code") or not row.get("source") or not row.get("evidence"):
            raise ValueError("issuer classification wajib memiliki symbol, profile_code, source, evidence")
        start = as_date(row.get("effective_from"), "issuer effective_from")
        end = as_date(row["effective_to"], "issuer effective_to") if row.get("effective_to") else None
        if end and end < start:
            raise ValueError(f"{symbol}: effective_to lebih awal dari effective_from")
        if symbol in result:
            raise ValueError(f"issuer classification duplikat untuk {symbol}")
        result[symbol] = {**row, "_start": start, "_end": end}
    return result

def load_filings(payload):
    if payload.get("schema_version") != 1 or not isinstance(payload.get("filings"), list):
        raise ValueError("filing approvals harus schema_version=1 dan memiliki filings[]")
    result = {}
    for row in payload["filings"]:
        digest = row.get("file_sha256")
        if not isinstance(digest, str) or len(digest) != 64 or digest in result:
            raise ValueError("file_sha256 filing kosong, tidak valid, atau duplikat")
        result[digest] = row
    return result

def preview(instance, registry, catalog, dictionary, sector_policy, issuers, filings):
    document = instance.get("document") or {}
    facts = (instance.get("extraction") or {}).get("facts")
    if not isinstance(facts, list) or not facts or len(facts) > MAX_FACTS:
        raise ValueError("parsed instance harus memiliki extraction.facts (1..250000)")
    mappings = registry.get("mappings")
    if registry.get("schema_version") != 1 or not isinstance(mappings, list) or len(mappings) > MAX_MAPPINGS:
        raise ValueError("mapping registry tidak valid")
    if sector_policy.get("schema_version") != 1:
        raise ValueError("sector policy schema_version tidak didukung")
    concepts = catalog.get("concepts") or []
    by_concept = {x.get("qname"): x for x in concepts if x.get("qname")}
    actual_fingerprint = taxonomy_fingerprint(concepts)
    metrics = {x.get("code"): x for x in dictionary.get("metrics", []) if isinstance(x, dict)}
    profiles = {x.get("code"): x for x in sector_policy.get("profiles", []) if isinstance(x, dict)}
    digest = document.get("sha256")
    symbol = str(document.get("symbol") or "").upper()
    filing_ref = document.get("filing_ref")
    filing = filings.get(digest)
    issuer = issuers.get(symbol)
    blocking = []
    if not digest or not filing: blocking.append("filing_not_in_approved_manifest")
    if not symbol or not filing_ref: blocking.append("issuer_or_filing_reference_missing")
    if document.get("taxonomy_version") != registry.get("taxonomy_version"): blocking.append("taxonomy_version_mismatch")
    if document.get("entry_point") != registry.get("entry_point"): blocking.append("entry_point_mismatch")
    if registry.get("taxonomy_fingerprint") != actual_fingerprint: blocking.append("taxonomy_fingerprint_missing_or_mismatch")
    if not issuer: blocking.append("issuer_classification_missing")
    elif issuer.get("review_status") != "approved" or issuer.get("profile_code") not in profiles:
        blocking.append("issuer_classification_not_approved_or_profile_unknown")
    if filing:
        if filing.get("review_status") != "approved": blocking.append("filing_not_approved")
        for field in ("filing_type", "audit_status", "restatement_status", "source_evidence", "period_start", "period_end", "period_basis"):
            if not filing.get(field): blocking.append("filing_approval_missing_" + field)
        for field in ("report_scope", "taxonomy_version", "entry_point"):
            if filing.get(field) != document.get(field): blocking.append("filing_" + field + "_mismatch")
    if issuer and filing:
        try:
            end = as_date(filing.get("period_end"), "filing period_end")
            if end < issuer["_start"] or (issuer["_end"] and end > issuer["_end"]):
                blocking.append("issuer_classification_not_effective_for_filing_period")
        except ValueError:
            blocking.append("filing_period_end_invalid")
    try:
        available = as_timestamp(document.get("available_at"), "document.available_at")
        fetched = as_timestamp(document.get("fetched_at"), "document.fetched_at")
        if fetched < available: blocking.append("fetched_at_precedes_available_at")
    except ValueError:
        available = fetched = None
        blocking.append("document_timestamps_invalid")
    if blocking:
        return {"validation_status": "xbrl_fundamental_mapping_preview",
            "summary": {"facts": len(facts), "mapping_candidates": 0, "blocking_issues": len(blocking), "runtime_eligible": 0},
            "document": {"symbol": symbol, "filing_ref": filing_ref, "sha256": digest},
            "candidates": [], "blocking_issues": blocking,
            "note": "Dokumen belum lolos gate awal; tidak ada fakta yang dipetakan."}

    facts_by_qname = {}
    for fact in facts: facts_by_qname.setdefault(fact.get("concept_qname"), []).append(fact)
    candidates, mapping_issues = [], []
    for mapping_index, mapping in enumerate(mappings, start=1):
        if not isinstance(mapping, dict) or mapping.get("review_status") != "approved": continue
        qname, metric_code = mapping.get("concept_qname"), mapping.get("fundamental_metric")
        metric, concept, issues = metrics.get(metric_code), by_concept.get(qname), []
        if not concept: issues.append("concept_not_in_taxonomy_catalog")
        if not metric: issues.append("metric_not_in_canonical_dictionary")
        elif not metric.get("xbrl_direct_fact_allowed"): issues.append("metric_prohibited_for_direct_xbrl_mapping")
        if mapping.get("issuer_profile") != issuer.get("profile_code"): issues.append("mapping_issuer_profile_mismatch")
        if not profiles.get(mapping.get("issuer_profile")): issues.append("mapping_issuer_profile_unknown")
        required = ("evidence", "reviewed_by", "reviewed_at", "accounting_equivalence_evidence",
            "issuer_classification_source", "issuer_classification_effective_from", "issuer_profile_evidence",
            "report_scope_policy", "period_alignment_policy", "unit_policy", "dimensions_policy")
        for field in required:
            if not mapping.get(field): issues.append("mapping_missing_" + field)
        try:
            as_timestamp(mapping.get("reviewed_at"), "mapping.reviewed_at")
            as_date(mapping.get("issuer_classification_effective_from"), "mapping effective date")
        except ValueError: issues.append("mapping_review_or_classification_date_invalid")
        if mapping.get("issuer_classification_source") != issuer.get("source"): issues.append("mapping_classification_source_mismatch")
        if mapping.get("issuer_profile_evidence") != issuer.get("evidence"): issues.append("mapping_issuer_evidence_mismatch")
        period_type = mapping.get("period_type")
        if concept and period_type not in ("instant", "duration"): issues.append("mapping_period_type_not_specific")
        if concept and concept.get("period_type") and concept.get("period_type") != period_type:
            issues.append("mapping_period_type_conflicts_with_taxonomy")
        if metric and metric.get("period_type") not in (period_type, "either"):
            issues.append("mapping_period_type_conflicts_with_metric_dictionary")
        report_policy, period_policy = mapping.get("report_scope_policy"), mapping.get("period_alignment_policy")
        if not isinstance(report_policy, dict) or document.get("report_scope") not in (report_policy.get("allowed_scopes") or []):
            issues.append("report_scope_not_explicitly_allowed")
        if not isinstance(period_policy, dict) or period_policy.get("approved_basis") != filing.get("period_basis"):
            issues.append("filing_period_basis_not_approved_by_mapping")
        unit_policy, dimension_policy = mapping.get("unit_policy"), mapping.get("dimensions_policy")
        if not isinstance(unit_policy, dict) or not isinstance(unit_policy.get("accepted_unit_measures"), list) or not unit_policy["accepted_unit_measures"]:
            issues.append("exact_unit_allowlist_required")
        if not isinstance(dimension_policy, dict) or not isinstance(dimension_policy.get("accepted_signatures"), list):
            issues.append("exact_dimension_signature_allowlist_required")
        if issues:
            mapping_issues.append({"mapping_index": mapping_index, "concept_qname": qname, "metric": metric_code, "issues": issues})
            continue
        for fact in facts_by_qname.get(qname, []):
            context = fact.get("context")
            if fact.get("context_resolution") != "resolved" or not isinstance(context, dict): continue
            if context.get("period_kind") != period_type or fact.get("is_nil"): continue
            unit = fact.get("unit_measure")
            if unit not in unit_policy["accepted_unit_measures"]: continue
            dim_sig = dimensions_signature(context)
            if dim_sig not in dimension_policy["accepted_signatures"]: continue
            value = finite_decimal(fact.get("numeric_value"))
            if value is None: continue
            start = context.get("start") if period_type == "duration" else None
            end = context.get("end") if period_type == "duration" else context.get("instant")
            try:
                filing_start, filing_end = as_date(filing.get("period_start"), "filing period_start"), as_date(filing.get("period_end"), "filing period_end")
                if period_type == "duration":
                    start_date, end_date = as_date(start, "context start"), as_date(end, "context end")
                    if end_date < start_date or start_date < filing_start or end_date > filing_end: continue
                    fiscal_period = end_date
                else:
                    fiscal_period = as_date(end, "context instant")
                    if fiscal_period != filing_end: continue
            except ValueError: continue
            candidates.append({"symbol": symbol, "metric": metric_code, "value": str(value), "unit": unit,
                "fiscal_period": fiscal_period.isoformat(), "period_type": period_type, "period_start": start,
                "period_end": end, "source": "idx.xbrl", "source_url": document.get("source_url"),
                "available_at": available.isoformat(), "fetched_at": fetched.isoformat(), "filing_ref": filing_ref,
                "file_sha256": digest, "taxonomy_version": document.get("taxonomy_version"),
                "entry_point": document.get("entry_point"), "concept_qname": qname,
                "context_ref": fact.get("context_ref"), "dimension_signature": dim_sig, "unit_measure": unit,
                "decimals": fact.get("decimals"), "precision": fact.get("precision"), "raw_value": fact.get("raw_value"),
                "mapping_index": mapping_index, "mapping_reviewer": mapping.get("reviewed_by"),
                "mapping_reviewed_at": mapping.get("reviewed_at"),
                "accounting_equivalence_evidence": mapping.get("accounting_equivalence_evidence"),
                "status": "needs_human_review", "runtime_eligible": False})
            if len(candidates) >= MAX_OUTPUTS: break
        if len(candidates) >= MAX_OUTPUTS: break
    return {"validation_status": "xbrl_fundamental_mapping_preview",
        "summary": {"facts": len(facts), "mapping_candidates": len(candidates),
            "mapping_review_issues": len(mapping_issues), "runtime_eligible": 0},
        "document": {"symbol": symbol, "filing_ref": filing_ref, "sha256": digest,
            "taxonomy_version": document.get("taxonomy_version"), "entry_point": document.get("entry_point"),
            "report_scope": document.get("report_scope"), "available_at": available.isoformat()},
        "candidates": candidates, "mapping_issues": mapping_issues,
        "policy": "Only approved exact-QName mappings with matching issuer classification, filing approval, period, report scope, exact unit and exact dimension signature produce review candidates. No conversions or derived metrics are performed.",
        "limitations": ["Candidates are not validated fundamental observations and are never runtime eligible.",
            "Human-maintained issuer and filing registers are checked structurally but their evidence is not independently authenticated.",
            "No accuracy interval equivalence, restatement supersession, comparative reconciliation, currency conversion, scaling, sign inversion, or aggregation.",
            "Derived metrics cannot be mapped from one raw fact.", "No database, network, importer, scoring, or trading signal is invoked."]}

def main():
    parser = argparse.ArgumentParser(description="Preview canonical fundamental candidates from reviewed XBRL evidence.")
    parser.add_argument("parsed_instance", type=Path)
    parser.add_argument("mapping_registry", type=Path)
    parser.add_argument("taxonomy_catalog", type=Path)
    parser.add_argument("metric_dictionary", type=Path)
    parser.add_argument("sector_policy", type=Path)
    parser.add_argument("issuer_classifications", type=Path)
    parser.add_argument("filing_approvals", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = preview(read_json(args.parsed_instance, "parsed instance"),
            read_json(args.mapping_registry, "mapping registry"), read_json(args.taxonomy_catalog, "taxonomy catalog"),
            read_json(args.metric_dictionary, "metric dictionary"), read_json(args.sector_policy, "sector policy"),
            load_issuers(read_json(args.issuer_classifications, "issuer classifications")),
            load_filings(read_json(args.filing_approvals, "filing approvals")))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from None
    print(json.dumps(result["summary"], ensure_ascii=False))
    print("READ ONLY: kandidat belum disetujui, runtime_eligible=0, database tidak disentuh.")

if __name__ == "__main__":
    main()
