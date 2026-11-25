"""Review normalisasi nilai, unit, periode, dan duplikasi fakta XBRL; lokal/read-only."""
import argparse
from collections import defaultdict
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path

MAX_INPUT_BYTES = 250 * 1024 * 1024
MAX_FACTS = 250_000


def load_json(path):
    size = path.stat().st_size
    if size <= 0 or size > MAX_INPUT_BYTES:
        raise ValueError(f"ukuran input harus 1 byte sampai {MAX_INPUT_BYTES} byte")
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def canonical_text(value):
    if value is None:
        return None
    return " ".join(str(value).split())


def context_signature(context):
    if not isinstance(context, dict):
        return None
    period_keys = ("instant", "start_date", "startDate", "end_date", "endDate", "forever", "period_kind")
    period = {key: context.get(key) for key in period_keys if context.get(key) is not None}
    dimensions = []
    for item in context.get("dimensions") or []:
        dimensions.append({
            "kind": item.get("kind"),
            "container": item.get("container"),
            "dimension_qname": item.get("dimension_qname"),
            "member_qname": item.get("member_qname"),
            "typed_member_xml": canonical_text(item.get("typed_member_xml")),
        })
    dimensions.sort(key=lambda item: json.dumps(item, sort_keys=True, ensure_ascii=False))
    payload = {
        "entity_scheme": context.get("entity_scheme"),
        "entity_identifier": context.get("entity_identifier"),
        "period": period,
        "dimensions": dimensions,
    }
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def unit_signature(fact):
    # Do not infer equivalence from display labels; preserve the parser's exact measure expression.
    value = fact.get("unit_measure")
    return canonical_text(value) if value is not None else None


def parse_decimal(value):
    if value is None:
        return None
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return number if number.is_finite() else None


def inspect_fact(fact):
    issues = []
    decimals = fact.get("decimals")
    precision = fact.get("precision")
    if decimals is not None and precision is not None:
        issues.append({"code": "decimals_and_precision_both_present", "severity": "review"})
    if decimals is not None and str(decimals).strip().upper() != "INF":
        try:
            int(decimals)
        except (TypeError, ValueError):
            issues.append({"code": "decimals_not_integer_or_INF", "severity": "review"})
    if precision is not None and str(precision).strip().upper() != "INF":
        try:
            if int(precision) < 1:
                raise ValueError
        except (TypeError, ValueError):
            issues.append({"code": "precision_not_positive_integer_or_INF", "severity": "review"})

    is_nil = bool(fact.get("is_nil"))
    raw_value = fact.get("raw_value")
    numeric = parse_decimal(fact.get("numeric_value"))
    if is_nil and raw_value not in (None, ""):
        issues.append({"code": "nil_fact_has_raw_value", "severity": "review"})
    if fact.get("unit_ref") and not fact.get("unit_measure"):
        issues.append({"code": "unit_reference_unresolved", "severity": "review"})
    if not is_nil and raw_value not in (None, "") and fact.get("unit_ref") and numeric is None:
        issues.append({"code": "numeric_value_not_normalized_by_parser", "severity": "review"})

    context = fact.get("context")
    if fact.get("context_resolution") != "resolved" or not isinstance(context, dict):
        issues.append({"code": "context_unresolved", "severity": "review"})
    elif context.get("period_kind") in (None, "invalid_or_missing"):
        issues.append({"code": "period_kind_missing_or_invalid", "severity": "review"})

    return {
        "fact_index": fact.get("fact_index"),
        "concept_qname": fact.get("concept_qname"),
        "context_ref": fact.get("context_ref"),
        "context_signature": context_signature(context),
        "unit_ref": fact.get("unit_ref"),
        "unit_signature": unit_signature(fact),
        "raw_value": raw_value,
        "numeric_value": str(numeric) if numeric is not None else None,
        "decimals": decimals,
        "precision": precision,
        "is_nil": is_nil,
        "issues": issues,
    }


def review(instance):
    extraction = instance.get("extraction") or {}
    facts = extraction.get("facts")
    if not isinstance(facts, list) or not facts:
        raise ValueError("input tidak berisi extraction.facts")
    if len(facts) > MAX_FACTS:
        raise ValueError(f"jumlah fakta melebihi batas {MAX_FACTS}")

    inspected = [inspect_fact(fact) for fact in facts]
    groups = defaultdict(list)
    for item in inspected:
        key = (
            item.get("concept_qname"),
            item.get("context_signature"),
            item.get("unit_signature"),
            item.get("unit_ref") if not item.get("unit_signature") else None,
            item.get("raw_value") is None and item.get("is_nil"),
            item.get("xml_lang"),
        )
        groups[key].append(item)

    duplicate_groups = []
    for key, items in groups.items():
        if len(items) < 2:
            continue
        values = {(item.get("numeric_value"), item.get("raw_value"), item.get("is_nil")) for item in items}
        duplicate_groups.append({
            "concept_qname": key[0],
            "context_signature": key[1],
            "unit_signature": key[2],
            "fact_indexes": [item.get("fact_index") for item in items],
            "classification": "exact_duplicate_values" if len(values) == 1 else "conflicting_duplicate_values",
            "value_variants": len(values),
            "status": "needs_review",
            "note": "Pengelompokan indikatif; konsistensi XBRL memerlukan evaluasi accuracy interval, tuple, language, dan aturan spesifikasi lengkap.",
        })

    issue_counts = defaultdict(int)
    for item in inspected:
        for issue in item["issues"]:
            issue_counts[issue["code"]] += 1

    return {
        "validation_status": "xbrl_fact_normalization_review",
        "fact_count": len(inspected),
        "summary": {
            "facts_with_review_issues": sum(bool(item["issues"]) for item in inspected),
            "duplicate_groups": len(duplicate_groups),
            "conflicting_duplicate_groups": sum(item["classification"] == "conflicting_duplicate_values" for item in duplicate_groups),
            "issue_counts": dict(sorted(issue_counts.items())),
        },
        "facts": inspected,
        "duplicate_groups": duplicate_groups,
        "limitations": [
            "Tidak mengubah nilai, melakukan pembulatan, atau mengonversi skala/unit secara otomatis.",
            "Unit signature mempertahankan ekspresi parser; tidak menyatakan dua ekspresi berbeda ekuivalen.",
            "Duplicate grouping adalah indikator review, bukan keputusan valid/invalid XBRL; accuracy interval, language, tuple, dimensions, dan aturan duplicate fact lengkap belum diterapkan.",
            "Periode hanya diringkas dari context yang sudah diparse; pemeriksaan periodType taxonomy dan konsistensi lintas filing belum dilakukan.",
            "Tidak ada mapping fundamental, koneksi database, request jaringan, atau sinyal BUY/HOLD/SELL.",
        ],
        "note": "Read-only review. Raw value dan provenance sumber tetap menjadi acuan; hasil tidak menulis stock_fundamental.",
    }


def main():
    parser = argparse.ArgumentParser(description="Review nilai, unit, periode, dan duplicate facts XBRL secara lokal.")
    parser.add_argument("instance_json", type=Path, help="JSON hasil parse_xbrl.py")
    parser.add_argument("--output", type=Path, required=True, help="Path output JSON")
    args = parser.parse_args()
    try:
        result = review(load_json(args.instance_json))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from None
    print(f"Review selesai: {result['fact_count']} fakta; ringkasan={json.dumps(result['summary'], ensure_ascii=False)}")
    print("READ ONLY: tidak ada koneksi database, request jaringan, atau perubahan database.")


if __name__ == "__main__":
    main()
