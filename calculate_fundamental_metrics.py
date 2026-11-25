"""Review-only fundamental calculations from approved, normalized observations.

This module is deliberately offline and read-only. It does not fetch prices,
write to a database, or make observations runtime eligible.
"""
import argparse
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation, DivisionByZero
import json
from pathlib import Path

MAX_BYTES = 100 * 1024 * 1024
MAX_OBSERVATIONS = 100_000
ZERO = Decimal("0")


def load_json(path, label):
    size = path.stat().st_size
    if size <= 0 or size > MAX_BYTES:
        raise ValueError(f"{label}: file kosong atau melebihi batas ukuran")
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def decimal_value(value):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return result if result.is_finite() else None


def timestamp(value, label):
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise ValueError(f"{label} harus ISO-8601") from None
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError(f"{label} harus memiliki timezone")
    return result.astimezone(timezone.utc)


def iso_date(value, label):
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        raise ValueError(f"{label} harus YYYY-MM-DD") from None


def observation_key(row):
    return (
        str(row.get("symbol", "")).upper(),
        row.get("metric"),
        row.get("period_start"),
        row.get("period_end"),
        row.get("period_type"),
        row.get("report_scope"),
        row.get("currency"),
        row.get("unit"),
    )


def validate_inputs(payload, approvals, as_of):
    if payload.get("schema_version") != 1:
        raise ValueError("observations schema_version harus 1")
    rows = payload.get("observations")
    if not isinstance(rows, list) or not rows or len(rows) > MAX_OBSERVATIONS:
        raise ValueError("observations harus berisi 1..100000 records")
    if approvals.get("schema_version") != 1 or not isinstance(approvals.get("approvals"), list):
        raise ValueError("approval manifest harus schema_version=1 dan approvals[]")
    approval_by_id = {}
    for item in approvals["approvals"]:
        identity = item.get("observation_id")
        if not identity or identity in approval_by_id:
            raise ValueError("observation_id approval kosong atau duplikat")
        approval_by_id[identity] = item

    accepted = []
    seen = set()
    for row in rows:
        identity = row.get("observation_id")
        if not identity or identity in seen:
            raise ValueError("observation_id observasi kosong atau duplikat")
        seen.add(identity)
        approval = approval_by_id.get(identity)
        if not approval or approval.get("status") != "approved":
            continue
        # Bind approval to the exact observation provenance/value, not only its ID.
        for field in ("file_sha256", "filing_ref", "metric", "value", "available_at"):
            if approval.get(field) != row.get(field):
                approval = None
                break
        if approval is None:
            continue
        required = ("symbol", "metric", "value", "unit", "period_type",
                    "period_end", "report_scope", "source", "source_url",
                    "filing_ref", "file_sha256", "available_at", "fetched_at")
        if any(row.get(field) in (None, "") for field in required):
            continue
        try:
            available = timestamp(row["available_at"], "available_at")
            fetched = timestamp(row["fetched_at"], "fetched_at")
            if fetched < available or available > as_of or fetched > as_of:
                continue
            end = iso_date(row["period_end"], "period_end")
            start = iso_date(row["period_start"], "period_start") if row.get("period_start") else None
            if row["period_type"] == "duration" and (start is None or start > end):
                continue
            if row["period_type"] == "instant" and start is not None:
                continue
            if row["period_type"] not in ("instant", "duration"):
                continue
            number = decimal_value(row["value"])
            if number is None:
                continue
            approved_at = timestamp(approval.get("approved_at"), "approved_at")
            if approved_at > as_of or not approval.get("reviewer") or not approval.get("evidence"):
                continue
        except ValueError:
            continue
        accepted.append({**row, "_value": number, "_start": start, "_end": end,
                         "_available": available, "_approval": approval})
    return accepted


def same_period(a, b):
    return (a.get("period_type") == b.get("period_type")
            and a.get("_start") == b.get("_start")
            and a.get("_end") == b.get("_end")
            and a.get("report_scope") == b.get("report_scope")
            and a.get("currency") == b.get("currency"))


def latest_unique(rows, metric, symbol):
    matches = [x for x in rows if x["metric"] == metric and x["symbol"] == symbol]
    if not matches:
        return None
    matches.sort(key=lambda x: (x["_end"], x["_available"]), reverse=True)
    first = matches[0]
    # Ambiguous observations at the same period are never silently selected.
    peers = [x for x in matches if observation_key(x) == observation_key(first)]
    values = {x["_value"] for x in peers}
    return first if len(values) == 1 else None


def paired(rows, metric, anchor):
    candidates = [x for x in rows if x["symbol"] == anchor["symbol"]
                  and x["metric"] == metric and same_period(x, anchor)]
    if not candidates:
        return None
    candidates.sort(key=lambda x: x["_available"], reverse=True)
    top = candidates[0]
    peers = [x for x in candidates if observation_key(x) == observation_key(top)]
    return top if len({x["_value"] for x in peers}) == 1 else None


def emit(symbol, metric, value, unit, inputs, formula, caveats):
    return {
        "symbol": symbol, "metric": metric, "value": str(value), "unit": unit,
        "period_start": inputs[0]["period_start"], "period_end": inputs[0]["period_end"],
        "period_type": inputs[0]["period_type"], "report_scope": inputs[0]["report_scope"],
        "currency": inputs[0].get("currency"),
        "input_observation_ids": [x["observation_id"] for x in inputs],
        "source_filings": sorted({x["filing_ref"] for x in inputs}),
        "source_sha256": sorted({x["file_sha256"] for x in inputs}),
        "available_at": max(x["_available"] for x in inputs).isoformat(),
        "formula": formula, "caveats": caveats,
        "status": "needs_human_review", "runtime_eligible": False,
    }


def calculate(rows, market, sector_profiles, as_of):
    results, issues = [], []
    by_symbol = sorted({x["symbol"] for x in rows})
    market_rows = {}
    for item in market.get("prices", []):
        symbol = str(item.get("symbol") or "").upper()
        if not symbol:
            continue
        try:
            observed_at = timestamp(item.get("observed_at"), "market observed_at")
            price = decimal_value(item.get("close"))
            if price is None or price <= ZERO or observed_at > as_of:
                continue
        except ValueError:
            continue
        market_rows.setdefault(symbol, []).append({**item, "_price": price, "_observed": observed_at})

    for symbol in by_symbol:
        issuer = sector_profiles.get(symbol)
        if not issuer or issuer.get("review_status") != "approved" or not issuer.get("sector_profile"):
            issues.append({"symbol": symbol, "issue": "approved_sector_profile_missing"})
            continue
        profile = issuer["sector_profile"]
        revenue = latest_unique(rows, "revenue", symbol)
        net_income = latest_unique(rows, "net_income", symbol)
        equity = latest_unique(rows, "equity", symbol)
        liabilities = latest_unique(rows, "liabilities", symbol)

        # Ratios requiring an identical reporting period and report scope.
        for anchor in (revenue, net_income, equity, liabilities):
            if anchor is None:
                continue
            if anchor["period_type"] == "duration":
                pass
        if net_income and net_income["period_type"] == "duration":
            opening_date = net_income["_start"].fromordinal(net_income["_start"].toordinal() - 1)
            equity_points = [x for x in rows if x["symbol"] == symbol and x["metric"] == "equity"
                             and x["period_type"] == "instant"
                             and x["_end"] in (opening_date, net_income["_end"])
                             and x["report_scope"] == net_income["report_scope"]
                             and x.get("currency") == net_income.get("currency")]
            opening = next((x for x in equity_points if x["_end"] == opening_date), None)
            closing = next((x for x in equity_points if x["_end"] == net_income["_end"]), None)
            if opening and closing and opening["_value"] + closing["_value"] > ZERO:
                average_equity = (opening["_value"] + closing["_value"]) / Decimal("2")
                results.append(emit(symbol, "roe", net_income["_value"] / average_equity * 100,
                                    "percent", [net_income, opening, closing],
                                    "net_income / average(opening_equity, closing_equity) * 100",
                                    ["Requires opening and closing instant equity for the exact income period.",
                                     "Review accounting policy, equity movements and attribution to owners."]))
        if liabilities and equity and same_period(liabilities, equity) and equity["_value"] > ZERO:
            if profile in ("banking", "insurance", "securities"):
                issues.append({"symbol": symbol, "issue": "generic_der_not_applicable_without_sector_specific_policy"})
            else:
                results.append(emit(symbol, "der", liabilities["_value"] / equity["_value"],
                                    "ratio", [liabilities, equity],
                                    "total_liabilities / total_equity",
                                    ["Generic DER; confirm debt definition and lease/liability treatment for issuer sector."]))

        # Growth compares same metric, same duration length, scope and currency.
        for current in (revenue, net_income):
            if not current or current["period_type"] != "duration":
                continue
            prior_rows = [x for x in rows if x["symbol"] == symbol
                          and x["metric"] == current["metric"]
                          and x["period_type"] == "duration"
                          and x["report_scope"] == current["report_scope"]
                          and x.get("currency") == current.get("currency")
                          and x["_end"] < current["_start"]
                          and (current["_end"] - current["_start"]).days ==
                              (x["_end"] - x["_start"]).days]
            prior_rows.sort(key=lambda x: x["_end"], reverse=True)
            if not prior_rows:
                continue
            prior = prior_rows[0]
            if (current["_start"] - prior["_end"]).days != 1 or prior["_value"] == ZERO:
                continue
            growth = (current["_value"] - prior["_value"]) / abs(prior["_value"]) * 100
            metric_name = "revenue_growth" if current["metric"] == "revenue" else "earnings_growth"
            results.append(emit(symbol, metric_name, growth, "percent", [current, prior],
                                "(current_period - prior_period) / abs(prior_period) * 100",
                                ["Requires same duration length, scope, currency and adjacent periods.",
                                 "Negative prior values can make growth difficult to interpret."]))

        # Valuation requires a matching per-share observation and an explicitly timestamped market close.
        prices = sorted(market_rows.get(symbol, []), key=lambda x: x["_observed"], reverse=True)
        if prices:
            price = prices[0]
            eps = latest_unique(rows, "eps", symbol)
            bvps = latest_unique(rows, "book_value_per_share", symbol)
            for metric, denominator, formula in (
                ("per", eps, "market_close / earnings_per_share"),
                ("pbv", bvps, "market_close / book_value_per_share"),
            ):
                if not denominator or denominator["_value"] <= ZERO:
                    continue
                if price["_observed"] < denominator["_available"]:
                    continue
                if denominator["period_type"] != "duration" and metric == "per":
                    continue
                if metric == "per" and denominator.get("share_basis") != price.get("share_basis"):
                    issues.append({"symbol": symbol, "issue": "per_share_basis_mismatch"})
                    continue
                if metric == "pbv" and denominator.get("share_basis") != price.get("share_basis"):
                    issues.append({"symbol": symbol, "issue": "per_share_basis_mismatch"})
                    continue
                results.append({
                    "symbol": symbol, "metric": metric,
                    "value": str(price["_price"] / denominator["_value"]), "unit": "ratio",
                    "period_end": denominator["period_end"], "period_type": denominator["period_type"],
                    "report_scope": denominator["report_scope"], "currency": denominator.get("currency"),
                    "input_observation_ids": [denominator["observation_id"]],
                    "source_filings": [denominator["filing_ref"]],
                    "source_sha256": [denominator["file_sha256"]],
                    "available_at": max(price["_observed"], denominator["_available"]).isoformat(),
                    "market_observed_at": price["_observed"].isoformat(),
                    "formula": formula, "caveats": ["Past-period EPS/book value per share; confirm split, rights issue and share-count basis."],
                    "status": "needs_human_review", "runtime_eligible": False,
                })
    return results, issues


def main():
    parser = argparse.ArgumentParser(description="Calculate review-only fundamental metrics from approved observations.")
    parser.add_argument("observations", type=Path)
    parser.add_argument("approvals", type=Path)
    parser.add_argument("sector_profiles", type=Path)
    parser.add_argument("market_prices", type=Path)
    parser.add_argument("--as-of", required=True, help="ISO-8601 timestamp with timezone")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        as_of = timestamp(args.as_of, "as-of")
        observations = validate_inputs(load_json(args.observations, "observations"),
                                       load_json(args.approvals, "approvals"), as_of)
        sector_payload = load_json(args.sector_profiles, "sector profiles")
        if sector_payload.get("schema_version") != 1:
            raise ValueError("sector profiles schema_version harus 1")
        sectors = {}
        for item in sector_payload.get("issuers", []):
            symbol = str(item.get("symbol") or "").upper()
            if not symbol or symbol in sectors:
                raise ValueError("issuer sector kosong atau duplikat")
            sectors[symbol] = item
        market = load_json(args.market_prices, "market prices")
        if market.get("schema_version") != 1:
            raise ValueError("market prices schema_version harus 1")
        results, issues = calculate(observations, market, sectors, as_of)
        output = {"schema_version": 1, "calculated_at": as_of.isoformat(),
                  "summary": {"approved_observations_used": len(observations),
                              "calculation_candidates": len(results), "review_issues": len(issues),
                              "runtime_eligible": 0},
                  "candidates": results, "issues": issues,
                  "note": "Offline review output only. No DB writes, provider calls, auto-approval or trading signals."}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from None
    print(json.dumps(output["summary"], ensure_ascii=False))
    print("READ ONLY: seluruh hasil needs_human_review; runtime_eligible=0.")


if __name__ == "__main__":
    main()
