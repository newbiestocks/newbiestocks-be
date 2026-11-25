"""Review YTD versus discrete-period XBRL facts; local/read-only, no auto-normalization."""
import argparse
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path

MAX_FILES = 5000
MAX_JSON_BYTES = 250 * 1024 * 1024
MAX_FACTS = 250_000


def load_json(path):
    size = path.stat().st_size
    if size <= 0 or size > MAX_JSON_BYTES:
        raise ValueError(f"{path}: JSON kosong atau melebihi batas ukuran")
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def as_date(value, field):
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        raise ValueError(f"{field} harus YYYY-MM-DD") from None


def parse_timestamp(value):
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise ValueError("available_at harus ISO-8601") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("available_at wajib memiliki timezone")
    return parsed.astimezone(timezone.utc)


def decimal_value(value):
    if value is None:
        return None
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return result if result.is_finite() else None


def dimension_signature(context):
    dimensions = []
    for item in context.get("dimensions") or []:
        dimensions.append({
            "kind": item.get("kind"),
            "container": item.get("container"),
            "dimension_qname": item.get("dimension_qname"),
            "member_qname": item.get("member_qname"),
            "typed_member_xml": " ".join(str(item.get("typed_member_xml") or "").split()),
        })
    dimensions.sort(key=lambda item: json.dumps(item, sort_keys=True, ensure_ascii=False))
    raw = json.dumps(dimensions, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def read_manifest(path):
    payload = load_json(path)
    rows = payload.get("filings")
    if not isinstance(rows, list) or len(rows) > MAX_FILES:
        raise ValueError("manifest.filings harus array maksimal 5000 record")
    result = {}
    for row in rows:
        if not isinstance(row, dict) or not row.get("file_sha256"):
            raise ValueError("setiap manifest filing harus memiliki file_sha256")
        if row["file_sha256"] in result:
            raise ValueError("file_sha256 duplikat dalam manifest")
        result[row["file_sha256"]] = row
    return result


def collect_facts(parsed_directory, manifest):
    paths = sorted(parsed_directory.glob("*.json"))
    if not paths or len(paths) > MAX_FILES:
        raise ValueError("jumlah parsed JSON harus 1 sampai 5000")
    output = []
    issues = []
    for path in paths:
        payload = load_json(path)
        doc = payload.get("document") or {}
        extraction = payload.get("extraction") or {}
        digest = doc.get("sha256")
        row = manifest.get(digest)
        if not digest or row is None:
            issues.append({"file": path.name, "issue": "manifest_record_missing"})
            continue
        try:
            fiscal_start = as_date(row.get("fiscal_year_start"), "fiscal_year_start")
            filing_start = as_date(row.get("period_start"), "period_start")
            filing_end = as_date(row.get("period_end"), "period_end")
            available_at = str(doc.get("available_at") or "")
            if not available_at:
                raise ValueError("available_at missing")
        except ValueError as exc:
            issues.append({"file": path.name, "issue": str(exc)})
            continue
        if filing_end < filing_start:
            issues.append({"file": path.name, "issue": "filing_period_invalid"})
            continue
        if row.get("period_basis") not in ("ytd", "quarter", "annual", "unknown"):
            issues.append({"file": path.name, "issue": "period_basis_invalid"})
            continue
        if doc.get("report_scope") not in ("consolidated", "standalone"):
            issues.append({"file": path.name, "issue": "report_scope_unknown"})
            continue
        facts = extraction.get("facts") or []
        if len(facts) > MAX_FACTS:
            raise ValueError(f"{path.name}: facts melebihi batas")
        for fact in facts:
            context = fact.get("context")
            if fact.get("context_resolution") != "resolved" or not isinstance(context, dict):
                continue
            if context.get("period_kind") != "duration":
                continue
            start_raw, end_raw = context.get("start"), context.get("end")
            try:
                start = as_date(start_raw, "context.start")
                end = as_date(end_raw, "context.end")
            except ValueError:
                continue
            if end < start:
                continue
            # Only contexts beginning exactly on issuer fiscal-year start are cumulative candidates.
            is_ytd = start == fiscal_start and row.get("period_basis") in ("ytd", "annual")
            period_class = "ytd_or_annual_cumulative" if is_ytd else "discrete_or_other_duration"
            value = decimal_value(fact.get("numeric_value"))
            key = (
                str(doc.get("symbol") or "").upper(),
                doc.get("report_scope"),
                doc.get("taxonomy_version"),
                doc.get("entry_point"),
                fact.get("concept_qname"),
                fact.get("unit_measure"),
                dimension_signature(context),
                context.get("entity_scheme"),
                context.get("entity_identifier"),
            )
            output.append({
                "file": path.name,
                "sha256": digest,
                "symbol": doc.get("symbol"),
                "filing_ref": doc.get("filing_ref"),
                "filing_type": row.get("filing_type"),
                "period_basis": row.get("period_basis"),
                "period_start": start.isoformat(),
                "period_end": end.isoformat(),
                "fiscal_year_start": fiscal_start.isoformat(),
                "report_scope": doc.get("report_scope"),
                "taxonomy_version": doc.get("taxonomy_version"),
                "entry_point": doc.get("entry_point"),
                "available_at": available_at,
                "concept_qname": fact.get("concept_qname"),
                "context_ref": fact.get("context_ref"),
                "unit_measure": fact.get("unit_measure"),
                "dimension_signature": key[6],
                "entity_identifier": context.get("entity_identifier"),
                "period_class": period_class,
                "numeric_value": value,
                "raw_value": fact.get("raw_value"),
                "decimals": fact.get("decimals"),
                "key": key,
            })
    return output, issues


def review(parsed_directory, manifest_path):
    manifest = read_manifest(manifest_path)
    facts, issues = collect_facts(parsed_directory, manifest)
    cumulative = defaultdict(list)
    non_ytd = []
    for item in facts:
        if item["period_class"] == "ytd_or_annual_cumulative" and item["numeric_value"] is not None:
            cumulative[item["key"] + (item["fiscal_year_start"],)].append(item)
        elif item["period_class"] == "discrete_or_other_duration":
            non_ytd.append({
                "file": item["file"],
                "symbol": item["symbol"],
                "concept_qname": item["concept_qname"],
                "period_start": item["period_start"],
                "period_end": item["period_end"],
                "period_class": "discrete_or_other_duration",
                "status": "needs_review",
                "note": "Durasi bukan dimulai pada fiscal_year_start; jangan anggap otomatis sebagai quarter-only.",
            })

    candidates = []
    for group_key, items in cumulative.items():
        # Keep separate filings with same period end visible; do not silently choose a restatement.
        by_end = defaultdict(list)
        for item in items:
            by_end[item["period_end"]].append(item)
        ends = sorted(by_end)
        for previous_end, current_end in zip(ends, ends[1:]):
            previous_date = as_date(previous_end, "previous_end")
            current_date = as_date(current_end, "current_end")
            if current_date <= previous_date:
                continue
            for previous in by_end[previous_end]:
                for current in by_end[current_end]:
                    if previous["numeric_value"] is None or current["numeric_value"] is None:
                        continue
                    # A restated or revised prior filing may create multiple candidates; retain all.
                    delta = current["numeric_value"] - previous["numeric_value"]
                    prior_available = parse_timestamp(previous["available_at"])
                    current_available = parse_timestamp(current["available_at"])
                    candidate_available = max(prior_available, current_available)
                    candidates.append({
                        "symbol": current["symbol"],
                        "concept_qname": current["concept_qname"],
                        "unit_measure": current["unit_measure"],
                        "dimension_signature": current["dimension_signature"],
                        "entity_identifier": current["entity_identifier"],
                        "report_scope": current["report_scope"],
                        "taxonomy_version": current["taxonomy_version"],
                        "entry_point": current["entry_point"],
                        "fiscal_year_start": current["fiscal_year_start"],
                        "derived_interval_start": (previous_date + timedelta(days=1)).isoformat(),
                        "derived_interval_end": current_end,
                        "previous_cumulative": {
                            "file": previous["file"],
                            "filing_ref": previous["filing_ref"],
                            "period_end": previous_end,
                            "available_at": previous["available_at"],
                            "value": str(previous["numeric_value"]),
                            "decimals": previous["decimals"],
                        },
                        "current_cumulative": {
                            "file": current["file"],
                            "filing_ref": current["filing_ref"],
                            "period_end": current_end,
                            "available_at": current["available_at"],
                            "value": str(current["numeric_value"]),
                            "decimals": current["decimals"],
                        },
                        "candidate_delta": str(delta),
                        "candidate_available_at": candidate_available.isoformat(),
                        "uses_later_published_prior_filing": prior_available > current_available,
                        "status": "needs_human_review",
                        "runtime_eligible": False,
                        "warning": "Delta kumulatif adalah kandidat estimasi periode diskrit; review restatement, filing basis, decimals/accuracy, perubahan scope, dan ketersediaan pada tanggal analisis sebelum digunakan.",
                    })

    # Direct duration facts that don't begin at fiscal year start remain visible; no conversion attempted.
    return {
        "validation_status": "xbrl_interim_period_reconciliation_review",
        "summary": {
            "duration_facts_reviewed": len(facts),
            "cumulative_groups": len(cumulative),
            "candidate_period_deltas": len(candidates),
            "discrete_duration_facts": len(non_ytd),
            "input_issues": len(issues),
            "runtime_eligible": 0,
        },
        "candidate_period_deltas": candidates,
        "discrete_duration_facts": non_ytd,
        "input_issues": issues,
        "policy": "No annual/interim facts are merged or written back. A cumulative delta is a review candidate only, never an approved quarter value.",
        "limitations": [
            "Fiscal year start and period basis must be supplied from verified filing metadata; the tool does not infer issuer fiscal year.",
            "Consecutive available cumulative endpoints do not prove the intervening period is a standard fiscal quarter.",
            "Comparative columns, restatement supersession, accounting policy changes, currency/unit conversions, and XBRL accuracy interval equivalence are not resolved.",
            "As-of availability is retained for each source; callers must not use a later-published restatement for an earlier as-of date.",
            "No TTM calculation, fundamental mapping, database write, network access, or BUY/HOLD/SELL signal.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description="Review YTD/interim XBRL fact periods without automatic normalization.")
    parser.add_argument("parsed_directory", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = review(args.parsed_directory, args.manifest)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from None
    print(json.dumps(result["summary"], ensure_ascii=False))
    print("READ ONLY: kandidat delta tidak disetujui otomatis dan tidak ditulis ke database.")


if __name__ == "__main__":
    main()
