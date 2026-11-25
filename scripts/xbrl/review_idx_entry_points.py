"""Review issuer-to-IDX-XBRL-entry-point assignments from documented source files."""
import argparse
import csv
import json
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlparse

MAX_BYTES = 20 * 1024 * 1024
MAX_ROWS = 100_000
REQUIRED = {"symbol", "entry_point", "effective_from", "source_url", "available_at"}
ALLOWED = {
    "general_industry",
    "property_industry",
    "infrastructure_industry",
    "financial_sharia_industry",
    "securities_industry",
    "insurance_industry",
    "collective_investment_contract",
    "financing_industry",
}


def parse_date(value, field):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} harus berformat YYYY-MM-DD") from None


def parse_timestamp(value):
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise ValueError("available_at harus ISO-8601") from None
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("available_at wajib memiliki timezone")
    return result


def review(path):
    size = path.stat().st_size
    if size <= 0 or size > MAX_BYTES:
        raise ValueError("ukuran CSV harus 1 byte sampai 20 MiB")
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        headers = set(reader.fieldnames or [])
        missing = sorted(REQUIRED - headers)
        if missing:
            raise ValueError("kolom wajib tidak ada: " + ", ".join(missing))
        rows = list(reader)
    if len(rows) > MAX_ROWS:
        raise ValueError("jumlah baris melebihi 100000")

    seen = {}
    assignments, issues = [], []
    for number, row in enumerate(rows, start=2):
        symbol = (row.get("symbol") or "").strip().upper()
        entry = (row.get("entry_point") or "").strip()
        effective_from = (row.get("effective_from") or "").strip()
        effective_to = (row.get("effective_to") or "").strip()
        source_url = (row.get("source_url") or "").strip()
        available_at = (row.get("available_at") or "").strip()
        evidence_ref = (row.get("evidence_ref") or "").strip()
        local = []
        if not symbol or not symbol.replace(".", "").isalnum() or len(symbol) > 16:
            local.append("invalid_symbol")
        if entry not in ALLOWED:
            local.append("unknown_entry_point")
        try:
            start = parse_date(effective_from, "effective_from")
        except ValueError:
            start = None
            local.append("invalid_effective_from")
        try:
            end = parse_date(effective_to, "effective_to") if effective_to else None
        except ValueError:
            end = None
            local.append("invalid_effective_to")
        if start and end and end < start:
            local.append("effective_to_before_effective_from")
        parsed_url = urlparse(source_url)
        if parsed_url.scheme != "https" or not parsed_url.netloc:
            local.append("source_url_must_be_https")
        try:
            parse_timestamp(available_at)
        except ValueError:
            local.append("invalid_available_at_timezone")
        if not evidence_ref:
            local.append("evidence_reference_required")
        key = (symbol, effective_from)
        if key in seen and seen[key] != entry:
            local.append("conflicting_entry_points_for_same_symbol_and_effective_date")
        else:
            seen[key] = entry
        if local:
            issues.append({"csv_row": number, "symbol": symbol, "issues": local})
        else:
            assignments.append({
                "symbol": symbol,
                "entry_point": entry,
                "effective_from": effective_from,
                "effective_to": effective_to or None,
                "source_url": source_url,
                "available_at": available_at,
                "evidence_ref": evidence_ref,
                "status": "needs_review",
                "runtime_eligible": False,
            })

    return {
        "validation_status": "issuer_entry_point_review",
        "summary": {
            "rows": len(rows),
            "structurally_accepted": len(assignments),
            "rows_with_issues": len(issues),
            "distinct_symbols": len({item["symbol"] for item in assignments}),
            "entry_point_counts": {
                entry: sum(item["entry_point"] == entry for item in assignments)
                for entry in sorted(ALLOWED)
                if any(item["entry_point"] == entry for item in assignments)
            },
        },
        "assignments": assignments,
        "issues": issues,
        "policy": "All structurally accepted assignments remain needs_review and runtime_ineligible until independently checked against the official IDX issuer-to-entry-point list and effective period.",
        "limitations": [
            "No issuer assignment is embedded or inferred from ticker/name.",
            "This tool validates CSV structure and provenance fields only; it does not authenticate source content or determine issuer sector.",
            "IDX taxonomy entry point is a reporting presentation scope, not a substitute for IDX-IC issuer sector classification.",
            "No database, network, taxonomy mapping activation, fundamental scoring, or trading signals.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description="Review issuer to IDX XBRL entry point assignments.")
    parser.add_argument("csv_file", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = review(args.csv_file)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from None
    print(json.dumps(result["summary"], ensure_ascii=False))
    print("READ ONLY: seluruh assignment tetap needs_review dan tidak eligible untuk runtime.")


if __name__ == "__main__":
    main()
