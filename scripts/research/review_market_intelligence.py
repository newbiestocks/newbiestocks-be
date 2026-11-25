"""Offline IHSG/market breadth and regime review.

Consumes locally prepared daily market snapshots only. No provider calls,
scraping, database writes, or production trading signals.
"""
import argparse
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from math import sqrt
from pathlib import Path
from statistics import pstdev
from urllib.parse import urlparse
import json

MAX_BYTES = 100 * 1024 * 1024
MAX_ROWS = 20_000
MAX_HISTORY = 2_000


def read_json(path):
    size = path.stat().st_size
    if size <= 0 or size > MAX_BYTES:
        raise ValueError("input kosong atau melebihi 100 MiB")
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def decimal_value(value, label, *, positive=False, nonnegative=False):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"{label} bukan angka valid") from None
    if not result.is_finite():
        raise ValueError(f"{label} harus finite")
    if positive and result <= 0:
        raise ValueError(f"{label} harus > 0")
    if nonnegative and result < 0:
        raise ValueError(f"{label} tidak boleh negatif")
    return result


def parse_time(value, label):
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise ValueError(f"{label} harus ISO-8601") from None
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError(f"{label} wajib timezone-aware")
    return result.astimezone(timezone.utc)


def parse_date(value, label):
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        raise ValueError(f"{label} harus YYYY-MM-DD") from None


def validate_provenance(row, label, market_date, as_of):
    source = row.get("source")
    source_url = row.get("source_url")
    parsed = urlparse(str(source_url or ""))
    if not source or not row.get("source_evidence") or row.get("source_review_status") != "approved":
        raise ValueError(f"{label}: source approval/evidence wajib")
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError(f"{label}: source_url harus HTTPS")
    fetched = parse_time(row.get("fetched_at"), f"{label} fetched_at")
    if fetched > as_of:
        raise ValueError(f"{label}: fetched_at setelah as-of")
    if parse_date(row.get("market_date"), f"{label} market_date") != market_date:
        raise ValueError(f"{label}: market_date tidak cocok")


def summarize_benchmark(benchmark, market_date, as_of):
    validate_provenance(benchmark, "benchmark", market_date, as_of)
    symbol = str(benchmark.get("symbol") or "").upper()
    if not symbol:
        raise ValueError("benchmark symbol wajib")
    history = benchmark.get("history")
    if not isinstance(history, list) or len(history) < 51 or len(history) > MAX_HISTORY:
        raise ValueError("benchmark history perlu 51..2000 sesi untuk SMA50 dan volatilitas")
    dates, closes = [], []
    for i, row in enumerate(history):
        d = parse_date(row.get("date"), f"history[{i}].date")
        close = decimal_value(row.get("close"), f"history[{i}].close", positive=True)
        dates.append(d)
        closes.append(close)
    if dates != sorted(dates) or len(set(dates)) != len(dates) or dates[-1] != market_date:
        raise ValueError("history harus unik, berurutan naik, dan berakhir pada market_date")
    daily_returns = [(float(closes[i] / closes[i - 1]) - 1.0) for i in range(1, len(closes))]
    sma20 = sum(closes[-20:], Decimal("0")) / Decimal("20")
    sma50 = sum(closes[-50:], Decimal("0")) / Decimal("50")
    return20 = closes[-1] / closes[-21] - 1
    volatility20 = Decimal(str(pstdev(daily_returns[-20:]) * sqrt(252)))
    close = closes[-1]
    if close > sma20 > sma50 and return20 > 0:
        regime = "bullish_candidate"
    elif close < sma20 < sma50 and return20 < 0:
        regime = "bearish_candidate"
    else:
        regime = "sideways_or_mixed"
    return {
        "symbol": symbol, "close": str(close), "sma20": str(sma20),
        "sma50": str(sma50), "return_20_sessions_pct": str(return20 * 100),
        "annualized_volatility_20_sessions_pct": str(volatility20 * 100),
        "regime_candidate": regime,
        "method": "close_vs_SMA20_SMA50_and_20_session_return_v1",
        "history_sessions": len(history),
        "source": benchmark["source"], "source_url": benchmark["source_url"],
        "source_evidence": benchmark["source_evidence"],
        "fetched_at": parse_time(benchmark["fetched_at"], "benchmark fetched_at").isoformat(),
    }


def summarize_constituents(rows, market_date, as_of):
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise ValueError("constituents harus array dengan maksimum 20000 baris")
    seen, valid = set(), []
    issues = []
    for index, row in enumerate(rows):
        symbol = str(row.get("symbol") or "").strip().upper()
        if not symbol or symbol in seen:
            issues.append({"row": index, "symbol": symbol or None, "issue": "missing_or_duplicate_symbol"})
            continue
        seen.add(symbol)
        try:
            validate_provenance(row, f"constituent {symbol}", market_date, as_of)
            close = decimal_value(row.get("close"), f"{symbol} close", positive=True)
            previous = decimal_value(row.get("previous_close"), f"{symbol} previous_close", positive=True)
            volume = decimal_value(row.get("volume"), f"{symbol} volume", nonnegative=True)
            traded_value = decimal_value(row.get("traded_value"), f"{symbol} traded_value", nonnegative=True)
            if close > previous:
                direction = "advancer"
            elif close < previous:
                direction = "decliner"
            else:
                direction = "unchanged"
            valid.append({"symbol": symbol, "sector": str(row.get("sector") or "unclassified"),
                          "direction": direction, "volume": volume, "traded_value": traded_value})
        except ValueError as exc:
            issues.append({"row": index, "symbol": symbol, "issue": str(exc)})
    counts = {key: sum(1 for row in valid if row["direction"] == key)
              for key in ("advancer", "decliner", "unchanged")}
    total = len(valid)
    sector_groups = {}
    for row in valid:
        group = sector_groups.setdefault(row["sector"], {"advancers": 0, "decliners": 0,
                                                           "unchanged": 0, "constituents": 0})
        group[row["direction"] + "s" if row["direction"] != "unchanged" else "unchanged"] += 1
        group["constituents"] += 1
    for group in sector_groups.values():
        group["net_advancers"] = group["advancers"] - group["decliners"]
    return {
        "constituents_received": len(rows), "constituents_valid": total,
        "advancers": counts["advancer"], "decliners": counts["decliner"],
        "unchanged": counts["unchanged"],
        "advance_decline_ratio": (None if counts["decliners"] == 0
                                  else round(counts["advancer"] / counts["decliners"], 4)),
        "net_advancers": counts["advancer"] - counts["decliner"],
        "advancer_pct": None if total == 0 else round(counts["advancer"] / total * 100, 4),
        "decliner_pct": None if total == 0 else round(counts["decliner"] / total * 100, 4),
        "total_volume": str(sum((x["volume"] for x in valid), Decimal("0"))),
        "total_traded_value": str(sum((x["traded_value"] for x in valid), Decimal("0"))),
        "sector_breadth": sector_groups, "issues": issues,
        "coverage_note": "Breadth hanya mencakup constituent rows valid yang disediakan; bukan klaim seluruh konstituen IDX.",
    }


def main():
    parser = argparse.ArgumentParser(description="Offline market intelligence review.")
    parser.add_argument("input", type=Path)
    parser.add_argument("--as-of", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        as_of = parse_time(args.as_of, "as-of")
        payload = read_json(args.input)
        if payload.get("schema_version") != 1:
            raise ValueError("schema_version harus 1")
        market_date = parse_date(payload.get("market_date"), "market_date")
        if market_date > as_of.date():
            raise ValueError("market_date setelah as-of")
        benchmark = summarize_benchmark(payload.get("benchmark") or {}, market_date, as_of)
        breadth = summarize_constituents(payload.get("constituents", []), market_date, as_of)
        result = {
            "schema_version": 1, "market_date": market_date.isoformat(), "as_of": as_of.isoformat(),
            "benchmark": benchmark, "market_breadth": breadth,
            "status": "needs_human_review", "runtime_eligible": False,
            "limitations": [
                "Regime is a transparent technical candidate, not a forecast or trading signal.",
                "Breadth/turnover aggregates only valid supplied constituents and may be incomplete.",
                "Sector labels and source approvals are supplied metadata and are not independently authenticated.",
                "No corporate-action adjustment, constituent universe reconstruction, or causal attribution is performed."
            ],
            "note": "Offline review only. No network, scraping, database writes, or orders."
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(str(exc)) from None
    print(json.dumps({"market_date": result["market_date"],
                      "regime_candidate": benchmark["regime_candidate"],
                      "valid_constituents": breadth["constituents_valid"],
                      "runtime_eligible": False}, ensure_ascii=False))
    print("READ ONLY: market regime/breadth remain review-only.")


if __name__ == "__main__":
    main()
