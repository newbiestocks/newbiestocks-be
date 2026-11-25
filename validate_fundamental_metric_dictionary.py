"""Validate sector XBRL mapping candidates against canonical fundamental metric semantics."""
import argparse
import json
from pathlib import Path

MAX_BYTES = 20 * 1024 * 1024
ALLOWED_PERIOD = {"instant", "duration", "either", "unknown"}


def load(path, label):
    size = path.stat().st_size
    if size <= 0 or size > MAX_BYTES:
        raise ValueError(f"{label}: ukuran file harus 1 byte sampai 20 MiB")
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def validate(registry, dictionary):
    if dictionary.get("schema_version") != 1:
        raise ValueError("metric dictionary schema_version tidak didukung")
    definitions = dictionary.get("metrics")
    if not isinstance(definitions, list):
        raise ValueError("metric dictionary.metrics harus berupa array")
    by_code = {}
    for item in definitions:
        if not isinstance(item, dict) or not isinstance(item.get("code"), str):
            raise ValueError("setiap definisi metrik harus memiliki code")
        if item["code"] in by_code:
            raise ValueError(f"kode metrik duplikat: {item['code']}")
        if item.get("period_type") not in ALLOWED_PERIOD:
            raise ValueError(f"period_type tidak valid untuk {item['code']}")
        by_code[item["code"]] = item

    findings = []
    for index, mapping in enumerate(registry.get("mappings") or [], start=1):
        if not isinstance(mapping, dict):
            findings.append({"index": index, "status": "blocked", "issues": ["mapping_not_object"]})
            continue
        code = mapping.get("fundamental_metric")
        metric = by_code.get(code)
        issues = []
        if metric is None:
            issues.append("metric_not_in_canonical_dictionary")
        else:
            if metric.get("xbrl_direct_fact_allowed") is not True:
                issues.append("metric_is_derived_or_requires_definition; direct XBRL concept mapping prohibited")
            expected = metric.get("period_type")
            supplied = mapping.get("period_type", "unknown")
            if expected != "either" and expected != "unknown" and supplied not in (expected, "unknown"):
                issues.append("mapping_period_type_conflicts_with_metric_dictionary")
            if expected == "unknown":
                issues.append("metric_definition_unresolved")
            if not mapping.get("unit_policy"):
                issues.append("unit_policy_required")
            if not mapping.get("dimensions_policy"):
                issues.append("dimensions_policy_required")
        if mapping.get("review_status") == "approved" and issues:
            issues.append("approved_status_not_allowed_for_dictionary_conflict")
        findings.append({
            "index": index,
            "concept_qname": mapping.get("concept_qname"),
            "sector_code": mapping.get("sector_code"),
            "fundamental_metric": code,
            "review_status": mapping.get("review_status", "draft"),
            "status": "blocked" if issues else "needs_accounting_review",
            "issues": issues,
            "runtime_eligible": False,
        })

    return {
        "validation_status": "fundamental_metric_semantic_review",
        "summary": {
            "dictionary_metrics": len(by_code),
            "registry_mappings": len(findings),
            "blocked": sum(item["status"] == "blocked" for item in findings),
            "needs_accounting_review": sum(item["status"] == "needs_accounting_review" for item in findings),
            "runtime_eligible": 0,
        },
        "findings": findings,
        "policy": "This review is a semantic guardrail only. All mappings remain runtime-ineligible; independent taxonomy, filing, sector, and accounting review is mandatory.",
        "limitations": [
            "The dictionary defines internal metric semantics, not IDX taxonomy concepts.",
            "No sector-specific concept mapping is supplied or inferred.",
            "No formula, unit conversion, aggregation, scoring, database write, or trading signal is produced.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description="Review mapping registry against fundamental metric dictionary.")
    parser.add_argument("registry", type=Path)
    parser.add_argument("metric_dictionary", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = validate(load(args.registry, "registry"), load(args.metric_dictionary, "metric dictionary"))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from None
    print(json.dumps(result["summary"], ensure_ascii=False))
    print("READ ONLY: seluruh mapping runtime-ineligible.")


if __name__ == "__main__":
    main()
