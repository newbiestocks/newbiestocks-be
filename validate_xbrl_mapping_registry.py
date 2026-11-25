"""Validasi registry mapping konsep XBRL IDX ke metrik fundamental; read-only."""
import argparse
import hashlib
import json
from datetime import date
from pathlib import Path

MAX_BYTES = 20 * 1024 * 1024
MAX_CONCEPTS = 100_000
ALLOWED_REVIEW = {"draft", "needs_review", "approved", "rejected"}
ALLOWED_PERIOD = {"instant", "duration", "either", "unknown"}


def read_json(path, label):
    size = path.stat().st_size
    if size <= 0 or size > MAX_BYTES:
        raise ValueError(f"{label}: ukuran file harus 1 byte sampai {MAX_BYTES} byte")
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def fingerprint_concepts(concepts):
    rows = sorted(
        (item.get("qname"), item.get("schema_file"), item.get("period_type"), item.get("balance"))
        for item in concepts
    )
    raw = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def validate(registry, catalog, sector_policy=None):
    concepts = catalog.get("concepts") or []
    if len(concepts) > MAX_CONCEPTS:
        raise ValueError("jumlah konsep taxonomy melebihi batas")
    by_qname = {item.get("qname"): item for item in concepts if item.get("qname")}
    profiles = {}
    if sector_policy is not None:
        if sector_policy.get("schema_version") != 1:
            raise ValueError("sector review policy schema_version tidak didukung")
        items = sector_policy.get("profiles")
        if not isinstance(items, list):
            raise ValueError("sector review policy profiles harus berupa array")
        profiles = {item.get("code"): item for item in items if isinstance(item, dict) and item.get("code")}
        if len(profiles) != len(items):
            raise ValueError("kode issuer_profile kosong atau duplikat")

    errors, warnings, checked = [], [], []
    if registry.get("schema_version") != 1:
        errors.append({"code": "unsupported_registry_schema_version"})
    if not registry.get("taxonomy_version") or not registry.get("entry_point"):
        errors.append({"code": "taxonomy_version_and_entry_point_required"})
    expected_fingerprint = registry.get("taxonomy_fingerprint")
    actual_fingerprint = fingerprint_concepts(concepts)
    if expected_fingerprint and expected_fingerprint != actual_fingerprint:
        errors.append({"code": "taxonomy_fingerprint_mismatch"})
    elif not expected_fingerprint:
        warnings.append({"code": "taxonomy_fingerprint_missing"})

    mappings = registry.get("mappings")
    if not isinstance(mappings, list):
        raise ValueError("registry.mappings harus berupa array")
    if len(mappings) > 20_000:
        raise ValueError("jumlah mapping melebihi batas 20000")

    seen = {}
    for index, mapping in enumerate(mappings, start=1):
        if not isinstance(mapping, dict):
            errors.append({"index": index, "code": "mapping_not_object"})
            continue
        concept = mapping.get("concept_qname")
        metric = mapping.get("fundamental_metric")
        sector = mapping.get("sector_code")
        status = mapping.get("review_status", "draft")
        local_errors = []
        if not concept or concept not in by_qname:
            local_errors.append("concept_not_found_in_selected_taxonomy")
        if not metric or not isinstance(metric, str):
            local_errors.append("fundamental_metric_required")
        if not sector or not isinstance(sector, str):
            local_errors.append("sector_code_required")
        if status not in ALLOWED_REVIEW:
            local_errors.append("invalid_review_status")
        period_type = mapping.get("period_type", "unknown")
        if period_type not in ALLOWED_PERIOD:
            local_errors.append("invalid_period_type")
        if mapping.get("entry_point") and mapping["entry_point"] != registry.get("entry_point"):
            local_errors.append("mapping_entry_point_conflicts_with_registry")

        if status == "approved":
            for field in ("evidence", "reviewed_by", "reviewed_at", "unit_policy", "dimensions_policy"):
                if not mapping.get(field):
                    local_errors.append(f"approved_mapping_requires_{field}")
            if period_type == "unknown":
                local_errors.append("approved_mapping_requires_known_period_type")
            if sector_policy is None:
                local_errors.append("approved_mapping_requires_sector_review_policy")
            else:
                profile_code = mapping.get("issuer_profile")
                if profile_code not in profiles:
                    local_errors.append("approved_mapping_requires_known_issuer_profile")
                for field in ("issuer_classification_source", "issuer_classification_effective_from", "issuer_profile_evidence", "report_scope_policy", "period_alignment_policy", "accounting_equivalence_evidence"):
                    if not mapping.get(field):
                        local_errors.append(f"approved_mapping_requires_{field}")
                effective = mapping.get("issuer_classification_effective_from")
                if effective:
                    try:
                        date.fromisoformat(effective)
                    except (TypeError, ValueError):
                        local_errors.append("issuer_classification_effective_from_must_be_yyyy_mm_dd")
                if profile_code in profiles:
                    warnings.append({
                        "index": index,
                        "code": "issuer_profile_is_review_archetype_not_official_sector_classification",
                        "issuer_profile": profile_code,
                    })

        key = (sector, metric)
        if key in seen and seen[key] != concept:
            local_errors.append("multiple_concepts_map_to_same_sector_metric_without_explicit_aggregation")
        else:
            seen[key] = concept
        if concept in by_qname:
            taxonomy_period = by_qname[concept].get("period_type")
            if period_type not in ("unknown", "either") and taxonomy_period and taxonomy_period != period_type:
                local_errors.append("mapping_period_type_conflicts_with_taxonomy")
            if mapping.get("balance") and by_qname[concept].get("balance") and mapping["balance"] != by_qname[concept]["balance"]:
                local_errors.append("mapping_balance_conflicts_with_taxonomy")
        if local_errors:
            errors.append({"index": index, "concept_qname": concept, "sector_code": sector, "fundamental_metric": metric, "issues": local_errors})
        else:
            checked.append({
                "index": index,
                "concept_qname": concept,
                "sector_code": sector,
                "fundamental_metric": metric,
                "issuer_profile": mapping.get("issuer_profile"),
                "review_status": status,
                "eligible_for_runtime": False,
            })
            if status != "approved":
                warnings.append({"index": index, "code": "mapping_not_approved_runtime_ineligible", "review_status": status})
            else:
                warnings.append({"index": index, "code": "approved_requires_external_runtime_gate_and_independent_review"})

    return {
        "validation_status": "mapping_registry_review",
        "taxonomy": {
            "taxonomy_version": registry.get("taxonomy_version"),
            "entry_point": registry.get("entry_point"),
            "concept_count": len(concepts),
            "concept_fingerprint": actual_fingerprint,
        },
        "summary": {
            "mapping_count": len(mappings),
            "structurally_checked": len(checked),
            "approved_review_records": sum(item["review_status"] == "approved" for item in checked),
            "runtime_eligible": 0,
            "errors": len(errors),
            "warnings": len(warnings),
        },
        "mappings": checked,
        "errors": errors,
        "warnings": warnings,
        "runtime_policy": "This validator never enables runtime mappings. A separate application gate must verify issuer classification effective date, exact taxonomy version/entry point, filing scope, period, units, dimensions and accounting equivalence.",
        "limitations": [
            "Issuer profiles are accounting review archetypes, not official IDX-IC sector codes.",
            "No official IDX concept-to-metric mapping is pre-populated; actual taxonomy and filing evidence is required.",
            "The validator checks metadata completeness, not accounting equivalence or issuer classification authenticity.",
            "No automatic aggregation, unit conversion, sign inversion, period conversion, or cross-sector fallback.",
            "No database, network, fundamental writes, scoring, or trading signals.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description="Validasi registry mapping taxonomy XBRL per sektor.")
    parser.add_argument("registry", type=Path)
    parser.add_argument("taxonomy_catalog", type=Path)
    parser.add_argument("--sector-policy", type=Path, help="Kebijakan review akuntansi per profil industri")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        policy = read_json(args.sector_policy, "sector review policy") if args.sector_policy else None
        result = validate(read_json(args.registry, "registry"), read_json(args.taxonomy_catalog, "taxonomy catalog"), policy)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from None
    print(json.dumps(result["summary"], ensure_ascii=False))
    print("READ ONLY: tidak ada mapping yang diaktifkan; runtime_eligible selalu 0.")


if __name__ == "__main__":
    main()
