"""Offline, review-only unified stock scoring.

Domain scores are supplied by independently reviewed upstream engines.
This tool applies an approved sector policy; it does not generate raw domain
scores, fetch market data, access a database, or authorize trading.
"""
import argparse
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path

MAX_BYTES = 50 * 1024 * 1024
MAX_ROWS = 100_000
DOMAINS = ("fundamental", "technical", "valuation", "risk")


def read_json(path, label):
    size = path.stat().st_size
    if size <= 0 or size > MAX_BYTES:
        raise ValueError(f"{label}: file kosong atau melebihi 50 MiB")
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def parse_time(value, label):
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise ValueError(f"{label} harus ISO-8601") from None
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError(f"{label} wajib memiliki timezone")
    return result.astimezone(timezone.utc)


def number(value, label):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"{label} bukan angka valid") from None
    if not result.is_finite():
        raise ValueError(f"{label} harus finite")
    return result


def load_policy(payload):
    if payload.get("schema_version") != 1:
        raise ValueError("scoring policy schema_version harus 1")
    profiles = {}
    for profile in payload.get("sector_profiles", []):
        key = profile.get("sector_profile")
        if not key or key in profiles:
            raise ValueError("sector_profile kosong atau duplikat")
        if profile.get("review_status") != "approved" or not profile.get("evidence") or not profile.get("reviewer"):
            raise ValueError(f"sector profile {key}: approval/evidence/reviewer wajib")
        weights = profile.get("weights")
        if not isinstance(weights, dict) or set(weights) != set(DOMAINS):
            raise ValueError(f"sector profile {key}: weights wajib untuk empat domain")
        parsed = {d: number(weights[d], f"weight {d}") for d in DOMAINS}
        if any(v < 0 or v > 1 for v in parsed.values()) or sum(parsed.values()) != Decimal("1"):
            raise ValueError(f"sector profile {key}: bobot harus 0..1 dan total tepat 1")
        thresholds = profile.get("thresholds", {})
        sell_max = number(thresholds.get("sell_max"), "sell_max")
        buy_min = number(thresholds.get("buy_min"), "buy_min")
        risk_floor = number(thresholds.get("minimum_safe_risk_score"), "minimum_safe_risk_score")
        if not (0 <= sell_max < buy_min <= 100 and 0 <= risk_floor <= 100):
            raise ValueError(f"sector profile {key}: thresholds tidak valid")
        min_coverage = number(profile.get("minimum_weight_coverage"), "minimum_weight_coverage")
        if not (0 < min_coverage <= 1):
            raise ValueError(f"sector profile {key}: minimum_weight_coverage harus (0,1]")
        profiles[key] = {
            "weights": parsed, "sell_max": sell_max, "buy_min": buy_min,
            "risk_floor": risk_floor, "min_coverage": min_coverage,
            "evidence": profile["evidence"], "reviewer": profile["reviewer"],
            "reviewed_at": parse_time(profile.get("reviewed_at"), "profile reviewed_at"),
        }
    return profiles


def approved_scores(payload, approvals, as_of):
    if payload.get("schema_version") != 1 or not isinstance(payload.get("scores"), list):
        raise ValueError("domain scores schema_version=1 dan scores[] wajib")
    if approvals.get("schema_version") != 1 or not isinstance(approvals.get("approvals"), list):
        raise ValueError("score approvals schema_version=1 dan approvals[] wajib")
    if len(payload["scores"]) > MAX_ROWS or len(approvals["approvals"]) > MAX_ROWS:
        raise ValueError("jumlah record melebihi batas")
    approval_map = {}
    for approval in approvals["approvals"]:
        identity = approval.get("score_id")
        if not identity or identity in approval_map:
            raise ValueError("score_id approval kosong/duplikat")
        approval_map[identity] = approval
    result = {}
    seen = set()
    for row in payload["scores"]:
        identity = row.get("score_id")
        if not identity or identity in seen:
            raise ValueError("score_id kosong/duplikat")
        seen.add(identity)
        approval = approval_map.get(identity)
        if not approval or approval.get("status") != "approved_for_scoring":
            continue
        # Approval is tied to the exact score payload, not just a reusable ID.
        if any(approval.get(field) != row.get(field)
               for field in ("symbol", "domain", "score", "source_ref", "available_at")):
            continue
        if row.get("domain") not in DOMAINS or not row.get("symbol") or not row.get("source_ref"):
            continue
        value = number(row.get("score"), "domain score")
        if not 0 <= value <= 100:
            continue
        available = parse_time(row.get("available_at"), "score available_at")
        approved_at = parse_time(approval.get("approved_at"), "score approved_at")
        if available > as_of or approved_at > as_of or not approval.get("reviewer") or not approval.get("evidence"):
            continue
        symbol = str(row["symbol"]).upper()
        result.setdefault(symbol, {})
        domain = row["domain"]
        # Multiple approved score candidates for the same domain are ambiguous.
        if domain in result[symbol]:
            result[symbol][domain] = None
        else:
            result[symbol][domain] = {
                "score": value, "score_id": identity, "source_ref": row["source_ref"],
                "available_at": available, "approval": approval,
            }
    return result


def score_all(scores, profiles, issuers, as_of):
    candidates, issues = [], []
    for symbol in sorted(scores):
        issuer = issuers.get(symbol)
        if not issuer or issuer.get("review_status") != "approved":
            issues.append({"symbol": symbol, "issue": "issuer_sector_classification_not_approved"})
            continue
        profile_name = issuer.get("sector_profile")
        policy = profiles.get(profile_name)
        if not policy or issuer.get("evidence") is None:
            issues.append({"symbol": symbol, "issue": "approved_sector_scoring_policy_missing"})
            continue
        available = scores[symbol]
        if any(value is None for value in available.values()):
            issues.append({"symbol": symbol, "issue": "ambiguous_multiple_scores_for_domain"})
            continue
        if "risk" not in available:
            issues.append({"symbol": symbol, "issue": "risk_score_required"})
            continue
        weight_coverage = sum(policy["weights"][d] for d in available)
        if weight_coverage < policy["min_coverage"]:
            issues.append({"symbol": symbol, "issue": "insufficient_domain_weight_coverage",
                           "weight_coverage": str(weight_coverage)})
            continue
        weighted = sum(policy["weights"][d] * available[d]["score"] for d in available)
        composite = weighted / weight_coverage
        risk = available["risk"]["score"]
        if risk < policy["risk_floor"]:
            label = "SELL_CANDIDATE_RISK_VETO"
        elif composite >= policy["buy_min"]:
            label = "BUY_CANDIDATE"
        elif composite <= policy["sell_max"]:
            label = "SELL_CANDIDATE"
        else:
            label = "HOLD_CANDIDATE"
        candidates.append({
            "symbol": symbol, "sector_profile": profile_name,
            "composite_score": str(composite.quantize(Decimal("0.01"))),
            "weight_coverage": str((weight_coverage * 100).quantize(Decimal("0.01"))),
            "domain_scores": {d: str(available[d]["score"]) for d in DOMAINS if d in available},
            "decision_candidate": label,
            "risk_veto_triggered": risk < policy["risk_floor"],
            "score_sources": {d: {"score_id": available[d]["score_id"],
                                  "source_ref": available[d]["source_ref"],
                                  "available_at": available[d]["available_at"].isoformat()}
                              for d in DOMAINS if d in available},
            "policy_evidence": policy["evidence"], "policy_reviewer": policy["reviewer"],
            "policy_reviewed_at": policy["reviewed_at"].isoformat(),
            "issuer_classification_evidence": issuer["evidence"],
            "available_at": max(x["available_at"] for x in available.values()).isoformat(),
            "calculated_at": as_of.isoformat(),
            "status": "needs_human_review", "runtime_eligible": False,
            "disclaimer": "Decision candidate only; not an order or personalized investment recommendation."
        })
    return candidates, issues


def main():
    parser = argparse.ArgumentParser(description="Review-only unified stock scoring.")
    parser.add_argument("domain_scores", type=Path)
    parser.add_argument("score_approvals", type=Path)
    parser.add_argument("sector_policy", type=Path)
    parser.add_argument("issuer_classifications", type=Path)
    parser.add_argument("--as-of", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        as_of = parse_time(args.as_of, "as-of")
        scores = approved_scores(read_json(args.domain_scores, "domain scores"),
                                 read_json(args.score_approvals, "score approvals"), as_of)
        profiles = load_policy(read_json(args.sector_policy, "sector policy"))
        issuer_payload = read_json(args.issuer_classifications, "issuer classifications")
        if issuer_payload.get("schema_version") != 1:
            raise ValueError("issuer classifications schema_version harus 1")
        issuers = {}
        for item in issuer_payload.get("issuers", []):
            symbol = str(item.get("symbol") or "").upper()
            if not symbol or symbol in issuers:
                raise ValueError("issuer symbol kosong/duplikat")
            issuers[symbol] = item
        candidates, issues = score_all(scores, profiles, issuers, as_of)
        output = {
            "schema_version": 1, "as_of": as_of.isoformat(),
            "summary": {"symbols_with_approved_scores": len(scores),
                        "decision_candidates": len(candidates), "review_issues": len(issues),
                        "runtime_eligible": 0},
            "candidates": candidates, "issues": issues,
            "note": "Offline review only. No database, provider, auto-approval, orders, or production signals."
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from None
    print(json.dumps(output["summary"], ensure_ascii=False))
    print("READ ONLY: seluruh kandidat needs_human_review; runtime_eligible=0.")


if __name__ == "__main__":
    main()
