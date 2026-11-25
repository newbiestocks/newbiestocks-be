"""Build review-only trailing-twelve-month candidates from four adjacent XBRL period deltas."""
import argparse
from collections import defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path

MAX_INPUT_BYTES = 250 * 1024 * 1024
MAX_CANDIDATES = 250_000
MAX_TTM_OUTPUTS = 10_000


def load_json(path):
    size = path.stat().st_size
    if size <= 0 or size > MAX_INPUT_BYTES:
        raise ValueError("input JSON kosong atau melebihi batas ukuran")
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def as_date(value):
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        raise ValueError("tanggal interval harus YYYY-MM-DD") from None


def as_timestamp(value):
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise ValueError("candidate_available_at harus ISO-8601") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("candidate_available_at wajib memiliki timezone")
    return parsed.astimezone(timezone.utc)


def finite_decimal(value):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return number if number.is_finite() else None


def identity(candidate):
    return (
        str(candidate.get("symbol") or "").upper(),
        candidate.get("concept_qname"),
        candidate.get("unit_measure"),
        candidate.get("dimension_signature"),
        candidate.get("entity_identifier"),
        candidate.get("report_scope"),
        candidate.get("taxonomy_version"),
        candidate.get("entry_point"),
    )


def build_ttm(payload):
    if payload.get("validation_status") != "xbrl_interim_period_reconciliation_review":
        raise ValueError("input bukan output review_xbrl_interim_periods.py")
    candidates = payload.get("candidate_period_deltas")
    if not isinstance(candidates, list) or len(candidates) > MAX_CANDIDATES:
        raise ValueError("candidate_period_deltas harus array maksimal 250000")
    groups = defaultdict(list)
    rejected = 0
    for item in candidates:
        if item.get("status") != "needs_human_review" or item.get("runtime_eligible") is not False:
            rejected += 1
            continue
        value = finite_decimal(item.get("candidate_delta"))
        try:
            start = as_date(item.get("derived_interval_start"))
            end = as_date(item.get("derived_interval_end"))
            available = as_timestamp(item.get("candidate_available_at"))
        except ValueError:
            rejected += 1
            continue
        if value is None or end < start:
            rejected += 1
            continue
        prepared = dict(item)
        prepared["_value"] = value
        prepared["_start"] = start
        prepared["_end"] = end
        prepared["_available"] = available
        groups[identity(item)].append(prepared)

    output = []
    for key, items in groups.items():
        by_start = defaultdict(list)
        for item in items:
            by_start[item["_start"]].append(item)
        for start_item in items:
            path = [start_item]

            def extend(current):
                if len(output) >= MAX_TTM_OUTPUTS:
                    return
                if len(path) == 4:
                    first, last = path[0], path[-1]
                    span_days = (last["_end"] - first["_start"]).days + 1
                    if not 330 <= span_days <= 400:
                        return
                    total = sum((part["_value"] for part in path), Decimal("0"))
                    availability = max(part["_available"] for part in path)
                    output.append({
                        "symbol": key[0],
                        "concept_qname": key[1],
                        "unit_measure": key[2],
                        "dimension_signature": key[3],
                        "entity_identifier": key[4],
                        "report_scope": key[5],
                        "taxonomy_version": key[6],
                        "entry_point": key[7],
                        "fiscal_year_starts": sorted({part.get("fiscal_year_start") for part in path if part.get("fiscal_year_start")}),
                        "ttm_period_start": first["_start"].isoformat(),
                        "ttm_period_end": last["_end"].isoformat(),
                        "span_days": span_days,
                        "ttm_candidate_value": str(total),
                        "candidate_available_at": availability.isoformat(),
                        "source_periods": [{
                            "period_start": part["_start"].isoformat(),
                            "period_end": part["_end"].isoformat(),
                            "candidate_delta": str(part["_value"]),
                            "candidate_available_at": part["_available"].isoformat(),
                            "previous_filing_ref": (part.get("previous_cumulative") or {}).get("filing_ref"),
                            "current_filing_ref": (part.get("current_cumulative") or {}).get("filing_ref"),
                            "previous_file": (part.get("previous_cumulative") or {}).get("file"),
                            "current_file": (part.get("current_cumulative") or {}).get("file"),
                        } for part in path],
                        "status": "needs_human_review",
                        "runtime_eligible": False,
                        "warning": "TTM adalah penjumlahan empat kandidat delta berurutan, bukan metrik final. Review kesetaraan akuntansi, restatement, perubahan kebijakan, akurasi decimals, dan cakupan periode sebelum digunakan.",
                    })
                    return
                next_start = date.fromordinal(current["_end"].toordinal() + 1)
                for next_item in by_start.get(next_start, []):
                    path.append(next_item)
                    extend(next_item)
                    path.pop()
                    if len(output) >= MAX_TTM_OUTPUTS:
                        return

            extend(start_item)
            if len(output) >= MAX_TTM_OUTPUTS:
                break
        if len(output) >= MAX_TTM_OUTPUTS:
            break

    return {
        "validation_status": "xbrl_ttm_candidate_review",
        "summary": {
            "input_period_deltas": len(candidates),
            "identity_groups": len(groups),
            "ttm_candidates": len(output),
            "rejected_candidates": rejected,
            "output_limit_reached": len(output) >= MAX_TTM_OUTPUTS,
            "runtime_eligible": 0,
        },
        "ttm_candidates": output,
        "policy": "Only four exactly adjacent duration intervals with matching issuer, concept, unit, dimensions, entity, report scope, taxonomy, entry point, and fiscal-year identity are summed. No candidate is approved automatically.",
        "limitations": [
            "The 330-400 day window is a broad screening guard, not proof of an issuer's exact trailing twelve months.",
            "The tool trusts upstream period-delta candidates and does not resolve restatement supersession or comparative columns.",
            "XBRL decimals/precision accuracy intervals and accounting policy equivalence are not reconciled.",
            "No instant/balance-sheet facts are processed; only upstream duration deltas are accepted.",
            "All outputs remain review-only; no database write, fundamental mapping, or trading signal.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description="Create review-only TTM candidates from adjacent XBRL period deltas.")
    parser.add_argument("period_review_json", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = build_ttm(load_json(args.period_review_json))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from None
    print(json.dumps(result["summary"], ensure_ascii=False))
    print("READ ONLY: TTM kandidat tidak disetujui otomatis dan tidak ditulis ke database.")


if __name__ == "__main__":
    main()
