"""Scoring fundamental transparan dari rasio yang dilaporkan sumber.

Ambang di modul ini adalah heuristik aplikasi, bukan standar BEI atau rekomendasi.
Tidak ada rasio yang diturunkan dari data yang tidak tersedia.
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


WEIGHTS = {
    "profitability": Decimal("30"),
    "growth": Decimal("25"),
    "solvency": Decimal("20"),
    "valuation": Decimal("25"),
}
PERCENT_UNITS = {"%", "percent", "persen", "pct"}
MULTIPLE_UNITS = {"x", "kali", "times", "multiple"}


def _decimal(item):
    if not item:
        return None
    try:
        value = Decimal(str(item.get("value")))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return value if value.is_finite() else None


def _unit(item):
    return str(item.get("unit") or "").strip().casefold()


def _reported(metrics, name, accepted_units):
    item = metrics.get(name)
    if not item or _unit(item) not in accepted_units:
        return None
    return _decimal(item)


def _profitability(metrics):
    roe = _reported(metrics, "roe", PERCENT_UNITS)
    if roe is None:
        return None, {}
    if roe <= 0:
        points = Decimal("0")
    elif roe < 5:
        points = Decimal("8")
    elif roe < 10:
        points = Decimal("16")
    elif roe < 15:
        points = Decimal("24")
    else:
        points = Decimal("30")
    return points, {"roe": str(roe)}


def _growth(metrics):
    values = {
        key: _reported(metrics, key, PERCENT_UNITS)
        for key in ("revenue_growth", "earnings_growth")
    }
    available = [value for value in values.values() if value is not None]
    if not available:
        return None, {}
    growth = sum(available, Decimal("0")) / Decimal(len(available))
    if growth < 0:
        points = Decimal("0")
    elif growth < 5:
        points = Decimal("8")
    elif growth < 10:
        points = Decimal("16")
    elif growth < 20:
        points = Decimal("20")
    else:
        points = Decimal("25")
    return points, {key: str(value) for key, value in values.items() if value is not None}


def _solvency(metrics):
    der = _reported(metrics, "der", MULTIPLE_UNITS)
    if der is None or der < 0:
        return None, {}
    if der <= Decimal("0.5"):
        points = Decimal("20")
    elif der <= 1:
        points = Decimal("16")
    elif der <= 2:
        points = Decimal("10")
    else:
        points = Decimal("4")
    return points, {"der": str(der)}


def _valuation(metrics):
    per = _reported(metrics, "per", MULTIPLE_UNITS)
    pbv = _reported(metrics, "pbv", MULTIPLE_UNITS)
    earned = Decimal("0")
    possible = Decimal("0")
    evidence = {}
    if per is not None and per > 0:
        earned += (
            Decimal("13") if per <= 10 else
            Decimal("10") if per <= 15 else
            Decimal("7") if per <= 25 else Decimal("4")
        )
        possible += Decimal("13")
        evidence["per"] = str(per)
    if pbv is not None and pbv > 0:
        earned += (
            Decimal("12") if pbv <= 1 else
            Decimal("9") if pbv <= 2 else
            Decimal("6") if pbv <= 4 else Decimal("3")
        )
        possible += Decimal("12")
        evidence["pbv"] = str(pbv)
    if possible == 0:
        return None, {}
    return earned / possible * Decimal("25"), evidence


def calculate_fundamental_score(symbol, source, fiscal_period, metrics, as_of):
    """Skor 0-100 per sumber; skor hanya muncul jika >= 2 kategori tersedia."""
    calculators = {
        "profitability": _profitability,
        "growth": _growth,
        "solvency": _solvency,
        "valuation": _valuation,
    }
    categories = {}
    evidence = {}
    earned = Decimal("0")
    available_weight = Decimal("0")
    for name, calculator in calculators.items():
        points, used = calculator(metrics)
        if points is None:
            categories[name] = {"status": "unavailable", "score": None, "weight": str(WEIGHTS[name])}
            continue
        categories[name] = {
            "status": "available",
            "score": str(points.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
            "weight": str(WEIGHTS[name]),
        }
        earned += points
        available_weight += WEIGHTS[name]
        evidence.update(used)

    available_count = sum(1 for item in categories.values() if item["status"] == "available")
    score = None
    status = "insufficient_data"
    assessment = "Data belum cukup untuk menghitung skor"
    if available_count >= 2 and available_weight > 0:
        score = (earned / available_weight * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        status = "partial" if available_count < 3 else "calculated"
        assessment = (
            "Fundamental relatif kuat menurut heuristik"
            if score >= 75 else
            "Fundamental campuran menurut heuristik"
            if score >= 50 else
            "Fundamental perlu ditinjau menurut heuristik"
        )

    coverage = (available_weight / Decimal("100") * Decimal("100")).quantize(Decimal("0.01"))
    return {
        "symbol": symbol,
        "source": source,
        "fiscal_period": fiscal_period,
        "as_of": as_of,
        "score": str(score) if score is not None else None,
        "status": status,
        "assessment": assessment,
        "coverage_percent": str(coverage),
        "available_categories": available_count,
        "required_categories": 2,
        "categories": categories,
        "evidence": evidence,
        "caveats": [
            "Ambang skor adalah heuristik aplikasi, bukan standar resmi BEI.",
            "Perbandingan lintas sektor belum dilakukan; DER khususnya tidak setara antar-industri dan perlu kehati-hatian untuk perbankan/lembaga keuangan.",
            "PER dan PBV hanya dinilai jika rasio tersebut dilaporkan sumber dengan unit kelipatan yang dikenali.",
            "Skor bukan sinyal BUY, HOLD, SELL atau rekomendasi investasi.",
        ],
    }
