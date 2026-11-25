"""Evaluasi applicability XBRL fact-context terhadap hypercube taxonomy lokal."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

MAX_INPUT_BYTES = 250 * 1024 * 1024
MAX_FACTS = 250_000
MAX_CONCEPTS = 100_000
MAX_PATHS = 100_000


def load_json(path, label):
    size = path.stat().st_size
    if size <= 0 or size > MAX_INPUT_BYTES:
        raise ValueError(f"{label}: ukuran file harus 1 byte sampai {MAX_INPUT_BYTES} byte")
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def arc_suffix(relation):
    return (relation.get("arcrole") or "").rsplit("/", 1)[-1]


def parse_bool(value):
    if isinstance(value, bool):
        return value
    if value is None:
        return None
    normalized = str(value).strip().lower()
    if normalized in ("true", "1"):
        return True
    if normalized in ("false", "0"):
        return False
    return None


def build_hypercubes(catalog):
    """Join primary-item all/notAll arcs with bounded resolved dimension paths."""
    relationships = catalog.get("relationships") or []
    network = catalog.get("dimension_network") or {}
    paths = network.get("dimension_paths") or []
    if len(paths) > MAX_PATHS:
        raise ValueError("jumlah dimension paths melebihi batas")

    starts = network.get("hypercube_bindings")
    if starts is None:
        starts = []
        for relation in relationships:
            kind = arc_suffix(relation)
            if kind not in ("all", "notAll"):
                continue
            starts.append({
                "link_role": relation.get("link_role"),
                "primary_item": relation.get("source"),
                "hypercube": relation.get("target"),
                "arc_type": kind,
                "context_element": relation.get("context_element"),
                "closed": relation.get("closed"),
                "target_role": relation.get("target_role"),
                "effective": False,
            })

    grouped = {}
    for start in starts:
        key = (
            start.get("link_role"),
            start.get("primary_item"),
            start.get("hypercube"),
            start.get("arc_type"),
            start.get("target_role"),
        )
        grouped[key] = {
            **start,
            "closed": parse_bool(start.get("closed")),
            "dimensions": [],
            "network_complete": (
                not network.get("dimension_paths_truncated", False)
                and start.get("effective") is True
            ),
        }

    for path in paths:
        if path.get("path_type") != "hypercube_dimension":
            continue
        key = (
            path.get("link_role"),
            path.get("primary_item"),
            path.get("hypercube"),
            path.get("arc_type"),
            next((item.get("target_role") for item in path.get("relationship_chain", []) if item.get("relation_type") in ("all", "notAll")), None),
        )
        cube = grouped.get(key)
        if cube is not None:
            cube["dimensions"].append(path.get("dimension"))

    member_index = defaultdict(list)
    for path in paths:
        if path.get("path_type") == "dimension_member":
            key = (
                path.get("primary_item"),
                path.get("link_role"),
                path.get("hypercube"),
                path.get("dimension"),
            )
            member_index[key].append({
                "member": path.get("member"),
                "usable": parse_bool(path.get("member_usable")),
            })

    defaults = defaultdict(set)
    effective_defaults = network.get("effective_dimension_defaults")
    if effective_defaults is not None:
        for item in effective_defaults:
            defaults[(item.get("link_role"), item.get("dimension"))].add(item.get("member"))
    else:
        for relation in relationships:
            if arc_suffix(relation) == "dimension-default":
                defaults[(relation.get("link_role"), relation.get("source"))].add(relation.get("target"))

    return list(grouped.values()), member_index, defaults


def validate_cube(fact, context, cube, member_index, defaults, concept_qnames):
    issues = []
    dimensions = cube.get("dimensions") or []
    if not dimensions:
        return {
            "status": "unknown",
            "issues": [{"code": "hypercube_dimension_network_unavailable", "severity": "unknown"}],
        }

    context_element = cube.get("context_element")
    if context_element not in ("segment", "scenario"):
        issues.append({"code": "hypercube_context_element_unresolved", "severity": "unknown"})
        relevant = []
    else:
        relevant = [
            item for item in (context.get("dimensions") or [])
            if item.get("container") == context_element
        ]

    by_dimension = defaultdict(list)
    for item in relevant:
        dimension = item.get("dimension_qname")
        if not dimension:
            issues.append({"code": "context_dimension_qname_unresolved", "severity": "unknown"})
            continue
        by_dimension[dimension].append(item)

    if cube.get("closed") is True:
        allowed = set(dimensions)
        for dimension in by_dimension:
            if dimension not in allowed:
                issues.append({
                    "code": "closed_hypercube_extra_dimension",
                    "severity": "error",
                    "dimension": dimension,
                })
    elif cube.get("closed") is None:
        issues.append({"code": "hypercube_closed_attribute_unresolved", "severity": "unknown"})

    for dimension in dimensions:
        entries = by_dimension.get(dimension, [])
        if len(entries) > 1:
            issues.append({
                "code": "duplicate_dimension_in_hypercube_context",
                "severity": "error",
                "dimension": dimension,
            })
            continue
        if not entries:
            if defaults.get((cube.get("link_role"), dimension)):
                continue
            issues.append({
                "code": "required_dimension_missing_without_default",
                "severity": "error",
                "dimension": dimension,
            })
            continue

        entry = entries[0]
        if entry.get("kind") == "explicit":
            member = entry.get("member_qname")
            if not member:
                issues.append({"code": "explicit_member_unresolved", "severity": "unknown", "dimension": dimension})
                continue
            if member not in concept_qnames:
                issues.append({
                    "code": "explicit_member_concept_not_in_taxonomy",
                    "severity": "unknown",
                    "dimension": dimension,
                    "member": member,
                })
                continue
            if member in defaults.get((cube.get("link_role"), dimension), set()):
                issues.append({
                    "code": "explicit_default_member_reported",
                    "severity": "error",
                    "dimension": dimension,
                    "member": member,
                })
            candidates = member_index.get((cube.get("primary_item"), cube.get("link_role"), cube.get("hypercube"), dimension), [])
            if not candidates:
                issues.append({
                    "code": "member_relationships_unavailable",
                    "severity": "unknown",
                    "dimension": dimension,
                    "member": member,
                })
                continue
            matched = [item for item in candidates if item.get("member") == member]
            if not matched:
                issues.append({
                    "code": "member_not_in_hypercube_dimension_network",
                    "severity": "error",
                    "dimension": dimension,
                    "member": member,
                })
            elif any(item.get("usable") is False for item in matched):
                issues.append({
                    "code": "member_marked_not_usable",
                    "severity": "error",
                    "dimension": dimension,
                    "member": member,
                })
        elif entry.get("kind") == "typed":
            # typedDomainRef/type validation is performed by the structural validator;
            # this stage only confirms that a typed value is present.
            if not entry.get("typed_member_xml"):
                issues.append({"code": "typed_member_content_missing", "severity": "error", "dimension": dimension})
        else:
            issues.append({"code": "dimension_kind_unrecognized", "severity": "unknown", "dimension": dimension})

    if any(issue["severity"] == "error" for issue in issues):
        status = "invalid"
    elif issues:
        status = "unknown"
    else:
        status = "satisfied"
    return {"status": status, "issues": issues}


def evaluate(instance, catalog):
    facts = (instance.get("extraction") or {}).get("facts")
    if facts is None:
        facts = instance.get("facts")
    if not isinstance(facts, list) or not facts:
        raise ValueError("instance JSON tidak berisi extraction.facts atau facts")
    if len(facts) > MAX_FACTS:
        raise ValueError(f"jumlah fakta melebihi batas {MAX_FACTS}")

    concepts = catalog.get("concepts") or []
    if len(concepts) > MAX_CONCEPTS:
        raise ValueError(f"jumlah konsep melebihi batas {MAX_CONCEPTS}")
    concept_qnames = {item.get("qname") for item in concepts if item.get("qname")}
    cubes, member_index, defaults = build_hypercubes(catalog)

    by_primary = defaultdict(list)
    for cube in cubes:
        by_primary[cube.get("primary_item")].append(cube)

    results = []
    counts = defaultdict(int)
    for fact in facts:
        primary_item = fact.get("concept_qname")
        context = fact.get("context")
        if context is None and fact.get("context_resolution") != "resolved":
            result = {
                "fact_index": fact.get("fact_index"),
                "concept_qname": primary_item,
                "context_ref": fact.get("context_ref"),
                "status": "unresolved_context",
                "primary_item_status": "not_checked",
                "hypercube_checks": [],
                "issues": [{"code": "fact_context_unresolved", "severity": "unknown"}],
            }
            results.append(result)
            counts[result["status"]] += 1
            continue

        if not primary_item or primary_item not in concept_qnames:
            result = {
                "fact_index": fact.get("fact_index"),
                "concept_qname": primary_item,
                "context_ref": fact.get("context_ref"),
                "status": "unknown_primary_item",
                "primary_item_status": "not_found_in_taxonomy",
                "hypercube_checks": [],
                "issues": [{"code": "primary_item_concept_unresolved", "severity": "unknown"}],
            }
            results.append(result)
            counts[result["status"]] += 1
            continue

        applicable = by_primary.get(primary_item, [])
        if not applicable:
            result = {
                "fact_index": fact.get("fact_index"),
                "concept_qname": primary_item,
                "context_ref": fact.get("context_ref"),
                "status": "no_hypercube_relationship",
                "primary_item_status": "resolved",
                "hypercube_checks": [],
                "issues": [{"code": "no_all_or_notall_relationship_for_primary_item", "severity": "unknown"}],
            }
            results.append(result)
            counts[result["status"]] += 1
            continue

        checks = []
        for cube in applicable:
            check = validate_cube(fact, context or {}, cube, member_index, defaults, concept_qnames)
            if not cube.get("network_complete") and check["status"] == "satisfied":
                check["status"] = "unknown"
                check["issues"].append({"code": "dimension_network_truncated", "severity": "unknown"})
            if cube.get("arc_type") == "notAll":
                # notAll constraints must be evaluated together with the relevant
                # positive all relationship set and its effective relationship network.
                # Until that conjunction is modeled, never turn a local cube result
                # into a definitive valid/invalid fact conclusion.
                check["status"] = "unknown"
                check["issues"].append({
                    "code": "notall_conjunction_not_fully_evaluated",
                    "severity": "unknown",
                })
            checks.append({
                "arc_type": cube.get("arc_type"),
                "link_role": cube.get("link_role"),
                "hypercube": cube.get("hypercube"),
                "context_element": cube.get("context_element"),
                "closed": cube.get("closed"),
                **check,
            })

        errors = [item for item in checks if item["status"] == "invalid"]
        unknowns = [item for item in checks if item["status"] == "unknown"]
        status = "invalid" if errors else "needs_review" if unknowns else "structurally_satisfied"
        result = {
            "fact_index": fact.get("fact_index"),
            "concept_qname": primary_item,
            "context_ref": fact.get("context_ref"),
            "status": status,
            "primary_item_status": "resolved",
            "hypercube_checks": checks,
            "issues": [],
        }
        results.append(result)
        counts[status] += 1

    return {
        "validation_status": "fact_hypercube_applicability_review",
        "fact_count": len(results),
        "summary": dict(sorted(counts.items())),
        "facts": results,
        "limitations": [
            "Pemeriksaan menggunakan relasi taxonomy yang berhasil di-resolve oleh katalog; relationship equivalence dan priority/prohibition belum dijamin setara validator XBRL penuh.",
            "Aturan conjunction antar relationship set/ELR, targetRole kompleks, notAll, typed dimension, default member, dan contextElement memerlukan review spesifikasi serta validasi dengan taxonomy/instance resmi.",
            "Tidak memeriksa XML Schema typed-domain secara penuh, duplicate facts, accuracy/decimals, unit compatibility, formula assertions, atau seluruh XBRL Dimensions conformance.",
            "Tidak ada mapping akun fundamental dan hasil ini tidak boleh digunakan langsung untuk BUY/HOLD/SELL.",
        ],
        "note": "Hasil struktural awal untuk inspeksi; bukan sertifikasi validitas XBRL dan tidak menulis database.",
    }


def main():
    parser = argparse.ArgumentParser(
        description="Hubungkan fakta XBRL dengan context dan hypercube taxonomy; lokal/read-only."
    )
    parser.add_argument("instance_json", type=Path, help="JSON hasil parse_xbrl.py")
    parser.add_argument("taxonomy_catalog_json", type=Path, help="JSON hasil catalog_xbrl_taxonomy.py")
    parser.add_argument("--output", type=Path, required=True, help="Path output JSON")
    args = parser.parse_args()
    try:
        instance = load_json(args.instance_json, "instance JSON")
        catalog = load_json(args.taxonomy_catalog_json, "taxonomy catalog JSON")
        result = evaluate(instance, catalog)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from None
    print(
        f"Applicability selesai: {result['fact_count']} fakta; "
        f"ringkasan={json.dumps(result['summary'], ensure_ascii=False)}"
    )
    print("READ ONLY: tidak ada request jaringan, koneksi database, atau perubahan database.")
    print("STATUS: hasil struktural awal; review XBRL penuh belum dilakukan.")


if __name__ == "__main__":
    main()
