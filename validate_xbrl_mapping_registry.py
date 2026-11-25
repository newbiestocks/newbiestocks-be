"""Validasi registry mapping konsep XBRL IDX ke metrik fundamental; read-only."""
import argparse
import hashlib
import json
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


def validate(registry, catalog):
    concepts = catalog.get("concepts") or []
    if len(concepts) > MAX_CONCEPTS:
        raise ValueError("jumlah konsep taxonomy melebihi batas")
    by_qname = {item.get("qname"): item for item in concepts if item.get("qname")}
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
        if status == "approved":
            if not mapping.get("evidence"):
                local_errors.append("approved_mapping_requires_evidence")
            if not mapping.get("reviewed_by") or not mapping.get("reviewed_at"):
                local_errors.append("approved_mapping_requires_reviewer_and_timestamp")
            if period_type == "unknown":
                local_errors.append("approved_mapping_requires_known_period_type")
            if not mapping.get("unit_policy"):
                local_errors.append("approved_mapping_requires_unit_policy")
            if not mapping.get("dimensions_policy"):
                local_errors.append("approved_mapping_requires_dimensions_policy")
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
                "review_status": status,
                "eligible_for_runtime": status == "approved",
            })
            if status != "approved":
                warnings.append({"index": index, "code": "mapping_not_approved_runtime_ineligible", "review_status": status})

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
            "approved_runtime_eligible": sum(item["eligible_for_runtime"] for item in checked),
            "errors": len(errors),
            "warnings": len(warnings),
        },
        "mappings": checked,
        "errors": errors,
        "warnings": warnings,
        "runtime_policy": "Only approved mappings with matching taxonomy fingerprint, entry point, sector, period, unit and dimensions policy may be considered by a future integration. This validator does not load mappings into the application.",
        "limitations": [
            "No official IDX concept-to-metric mapping is pre-populated; mapping requires review against actual taxonomy and filing disclosures.",
            "This checks registry structure and basic taxonomy metadata only; it does not prove accounting equivalence or economic comparability.",
            "Sector codes must be tied to a verified issuer classification source and effective date.",
            "No automatic aggregation, unit conversion, sign inversion, period conversion, or fallback across sectors.",
            "No database, network, fundamental writes, scoring, or trading signals.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description="Validasi registry mapping taxonomy XBRL per sektor.")
    parser.add_argument("registry", type=Path)
    parser.add_argument("taxonomy_catalog", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = validate(read_json(args.registry, "registry"), read_json(args.taxonomy_catalog, "taxonomy catalog"))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from None
    print(json.dumps(result["summary"], ensure_ascii=False))
    print("READ ONLY: registry tidak diaktifkan dan database tidak disentuh.")


if __name__ == "__main__":
    main()
