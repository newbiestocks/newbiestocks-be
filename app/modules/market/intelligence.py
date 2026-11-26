"""Conservative, explainable daily signals from one validated OHLCV source."""
import json
from datetime import date, datetime, time, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import text

from app.db.connection import get_engine
from . import repository, service

WIB = ZoneInfo("Asia/Jakarta")
MAX_STALE_DAYS = 5
MIN_OBSERVATIONS = 50
SOURCE_PRICE_TOLERANCE_PERCENT = Decimal("2.0")
PUBLICATION_TIME = time(20, 45)


def signal_point_in_time_cutoff(signal_date: date, now: datetime | None = None) -> datetime:
    """Use the scheduled 20:45 WIB publication cutoff, never future observations."""
    current = now or datetime.now(WIB)
    if current.tzinfo is None:
        raise ValueError("Waktu saat ini harus memiliki zona waktu.")
    cutoff = datetime.combine(signal_date, PUBLICATION_TIME, tzinfo=WIB)
    if signal_date == current.astimezone(WIB).date():
        cutoff = min(cutoff, current.astimezone(WIB))
    return cutoff.astimezone(timezone.utc)


def _number(value):
    return None if value is None else Decimal(str(value))



def blend_news_score(base_score, news_context):
    """Blend validated headline sentiment at 10%; no news means no imputation."""
    if not news_context or int(news_context.get("article_count") or 0) <= 0:
        return base_score, None
    sentiment = Decimal(str(news_context.get("sentiment_score") or 0))
    sentiment = max(Decimal("-1"), min(Decimal("1"), sentiment))
    news_score = Decimal("50") + sentiment * Decimal("50")
    blended = base_score * Decimal("0.90") + news_score * Decimal("0.10")
    return max(Decimal("0"), min(Decimal("100"), blended)), news_score


def evaluate_symbol(symbol: str, source: str, signal_date: date | None = None, news_context=None):
    """Evaluate one symbol/source without mixing provider observations."""
    now = datetime.now(WIB)
    as_of = signal_date or now.date()
    point_in_time_cutoff = signal_point_in_time_cutoff(as_of, now)
    rows = repository.recent_closes(symbol, source, limit=250, as_of=as_of, available_by=point_in_time_cutoff)
    if not rows:
        return _no_signal(symbol, source, as_of, None, None, "Tidak ada data OHLCV tersimpan.")

    latest = rows[0]
    market_date = latest["market_date"]
    source_timestamp = latest["source_timestamp"]
    age_days = (as_of - market_date).days
    if age_days < 0:
        return _no_signal(symbol, source, as_of, market_date, source_timestamp, "Tanggal data berada di masa depan.", "invalid")
    if age_days > MAX_STALE_DAYS:
        return _no_signal(symbol, source, as_of, market_date, source_timestamp, f"Data penutupan sudah {age_days} hari; melewati batas kesegaran {MAX_STALE_DAYS} hari.", "stale")
    if len(rows) < MIN_OBSERVATIONS:
        return _no_signal(symbol, source, as_of, market_date, source_timestamp, f"Riwayat baru {len(rows)} observasi; minimum {MIN_OBSERVATIONS}.")

    # Reconcile same-session closes across providers without averaging prices.
    for other_source in [item["id"] for item in repository.available_sources("prices") if item["id"] != source]:
        other_rows = repository.recent_closes(symbol, other_source, limit=1, as_of=as_of, available_by=point_in_time_cutoff)
        if not other_rows or other_rows[0]["market_date"] != market_date:
            continue
        other_close = _number(other_rows[0]["close_price"])
        this_close = _number(latest["close_price"])
        if other_close is None or this_close is None or other_close <= 0 or this_close <= 0:
            continue
        difference = abs(this_close - other_close) / ((this_close + other_close) / Decimal("2")) * Decimal("100")
        if difference > SOURCE_PRICE_TOLERANCE_PERCENT:
            return _no_signal(symbol, source, as_of, market_date, source_timestamp,
                f"Konflik harga lintas sumber {difference:.2f}% pada sesi yang sama; batas toleransi {SOURCE_PRICE_TOLERANCE_PERCENT}%.", "invalid")

    snapshot = service.calculate_indicator_snapshot(rows)
    if not snapshot:
        return _no_signal(symbol, source, as_of, market_date, source_timestamp, "Indikator tidak dapat dihitung.")
    required = ("sma_20", "sma_50", "rsi_14", "macd_histogram", "volume_ratio_20")
    missing = [key for key in required if snapshot.get(key) is None]
    if missing:
        return _no_signal(symbol, source, as_of, market_date, source_timestamp, "Indikator wajib belum tersedia: " + ", ".join(missing) + ".")

    close = _number(snapshot["close_price"])
    sma20 = _number(snapshot["sma_20"])
    sma50 = _number(snapshot["sma_50"])
    rsi = _number(snapshot["rsi_14"])
    macd_hist = _number(snapshot["macd_histogram"])
    volume_ratio = _number(snapshot["volume_ratio_20"])
    if any(value is None or not value.is_finite() for value in (close, sma20, sma50, rsi, macd_hist, volume_ratio)):
        return _no_signal(symbol, source, as_of, market_date, source_timestamp, "Ada indikator non-finite; data ditolak.", "invalid")
    if close <= 0 or sma20 <= 0 or sma50 <= 0 or volume_ratio < 0 or not (0 <= rsi <= 100):
        return _no_signal(symbol, source, as_of, market_date, source_timestamp, "Nilai OHLCV/indikator berada di luar rentang valid.", "invalid")

    score = Decimal("0")
    rationale = []
    risks = []
    if close > sma20 > sma50:
        score += 30
        rationale.append("Tren positif: harga di atas SMA20 dan SMA20 di atas SMA50.")
    elif close > sma20:
        score += 20
        rationale.append("Harga berada di atas SMA20, tetapi konfirmasi SMA50 belum lengkap.")
    elif close < sma20 < sma50:
        score += 0
        rationale.append("Tren negatif: harga di bawah SMA20 dan SMA20 di bawah SMA50.")
    else:
        score += 10
        rationale.append("Struktur tren campuran di sekitar SMA20/SMA50.")

    if Decimal("50") <= rsi <= Decimal("65"):
        score += 25
        rationale.append(f"RSI {rsi:.2f} mendukung momentum tanpa kondisi jenuh beli.")
    elif Decimal("45") <= rsi < Decimal("50"):
        score += 15
        rationale.append(f"RSI {rsi:.2f} menunjukkan momentum belum kuat.")
    elif Decimal("65") < rsi <= Decimal("70"):
        score += 15
        rationale.append(f"RSI {rsi:.2f} kuat tetapi mulai mendekati area jenuh beli.")
        risks.append("Momentum mendekati area jenuh beli.")
    elif rsi > Decimal("70"):
        score += 5
        rationale.append(f"RSI {rsi:.2f} berada di area jenuh beli.")
        risks.append("Risiko koreksi meningkat karena RSI di atas 70.")
    elif rsi >= Decimal("35"):
        score += 8
        rationale.append(f"RSI {rsi:.2f} lemah; momentum belum mengonfirmasi kenaikan.")
    else:
        risks.append("RSI di bawah 35 menunjukkan tekanan jual/risiko volatilitas.")

    if macd_hist > 0:
        score += 20
        rationale.append("Histogram MACD positif.")
    else:
        rationale.append("Histogram MACD negatif atau belum mengonfirmasi momentum.")

    if volume_ratio >= Decimal("1.2"):
        score += 15
        rationale.append(f"Volume {volume_ratio:.2f}x rata-rata 20 sesi.")
    elif volume_ratio >= Decimal("0.8"):
        score += 10
        rationale.append(f"Volume relatif normal ({volume_ratio:.2f}x rata-rata 20 sesi).")
    else:
        score += 3
        rationale.append(f"Volume rendah ({volume_ratio:.2f}x rata-rata 20 sesi).")
        risks.append("Volume di bawah 80% rata-rata 20 sesi; konfirmasi partisipasi lemah.")

    if snapshot.get("previous_20_high") is not None:
        high20 = _number(snapshot["previous_20_high"])
        if high20 and close >= high20:
            score += 10
            rationale.append("Harga menembus atau menyamai high 20 sesi sebelumnya.")
        elif high20 and close >= high20 * Decimal("0.97"):
            score += 5
            rationale.append("Harga mendekati high 20 sesi sebelumnya.")
    else:
        risks.append("High 20 sesi sebelumnya belum tersedia.")

    # Optional fundamental confirmation: only consume already-reported, point-in-time ratios.
    # Missing fundamentals do not get imputed and do not block an otherwise valid technical read.
    fundamental = service.fundamental_score(symbol, None, point_in_time_cutoff)
    fundamental_rows = [
        item for item in fundamental.get("scores", [])
        if item.get("score") is not None and item.get("status") in ("partial", "calculated")
    ]
    fundamental_values = [Decimal(str(item["score"])) for item in fundamental_rows]
    if len(fundamental_values) > 1 and max(fundamental_values) - min(fundamental_values) > Decimal("25"):
        return _no_signal(symbol, source, as_of, market_date, source_timestamp,
            "Skor fundamental lintas sumber berbeda lebih dari 25 poin; perlu rekonsiliasi.", "invalid")
    if fundamental_values:
        fundamental_score = sum(fundamental_values, Decimal("0")) / Decimal(len(fundamental_values))
        source_labels = ", ".join(sorted({item["source"] for item in fundamental_rows}))
        if fundamental_score >= Decimal("75"):
            score += 5
            rationale.append(f"Konfirmasi fundamental relatif kuat ({fundamental_score:.2f}; sumber: {source_labels}).")
        elif fundamental_score <= Decimal("35"):
            score -= 5
            rationale.append(f"Konfirmasi fundamental lemah ({fundamental_score:.2f}; sumber: {source_labels}).")
            risks.append("Skor fundamental rendah; perhatikan kualitas dan keberlanjutan kinerja emiten.")
        else:
            rationale.append(f"Fundamental netral/campuran ({fundamental_score:.2f}; sumber: {source_labels}).")
    else:
        risks.append("Data fundamental point-in-time belum tersedia; skor teknikal tidak mendapat konfirmasi fundamental.")

    score = max(Decimal("0"), min(Decimal("100"), score))
    score, news_component_score = blend_news_score(score, news_context)
    if news_component_score is not None:
        rationale.append(f"Komponen berita 10%: {news_context['article_count']} judul relevan, skor sentimen {news_context['sentiment_score']:.2f}, nilai komponen {news_component_score:.2f}.")
        risks.append("Sentimen berasal dari heuristik judul berita; bukan analisis isi penuh atau bukti dampak kausal terhadap harga.")
    else:
        risks.append("Tidak ada berita relevan 7 hari terakhir; skor berita tidak diimputasi dan skor teknikal/fundamental tetap digunakan.")
    if score >= 70 and close > sma20 and macd_hist > 0 and rsi <= 70:
        signal = "BUY"
    elif score <= 30 and close < sma20 and macd_hist <= 0:
        signal = "SELL"
    else:
        signal = "HOLD"

    if len(rows) < 200:
        risks.append("Riwayat belum mencapai 200 sesi; SMA200 tidak digunakan sebagai konfirmasi.")
    risks.extend([
        "Skor 0–100 adalah skor heuristik gabungan teknikal/fundamental dan sentimen judul berita bila tersedia; bukan probabilitas keberhasilan atau confidence model.",
        "Confidence/probabilitas belum diterbitkan karena belum ada model terkalibrasi dan evaluasi out-of-sample.",
        "Sinyal berbasis OHLCV historis satu sumber; bukan jaminan hasil atau perintah transaksi.",
        "Kondisi indeks/makro, likuiditas, dan aksi korporasi belum menjadi komponen skor.",
    ])
    return {
        "symbol": symbol, "signal_date": as_of, "target_date": None, "source": source,
        "market_date": market_date, "source_timestamp": source_timestamp,
        "signal": signal, "score": score.quantize(Decimal("0.01")),
        "confidence": None, "data_status": "validated",
        "rationale": rationale, "risk_notes": risks,
    }


def _no_signal(symbol, source, signal_date, market_date, source_timestamp, reason, status="insufficient_data"):
    return {
        "symbol": symbol, "signal_date": signal_date, "target_date": None, "source": source,
        "market_date": market_date,
        "source_timestamp": source_timestamp,
        "signal": "NO SIGNAL", "score": None, "confidence": None,
        "data_status": status, "rationale": [reason],
        "risk_notes": ["Tidak ada sinyal transaksi yang diterbitkan karena prasyarat kualitas data belum terpenuhi."],
    }


def _percent(numerator, denominator):
    if not denominator:
        return None
    return (Decimal(numerator) * Decimal("100") / Decimal(denominator)).quantize(Decimal("0.01"))


def summarize_market_regime(rows, universe_total, signal_date, source):
    """Summarize breadth and sector participation without inventing missing observations."""
    rows = list(rows or [])
    covered = len(rows)
    sma20_rows = [row for row in rows if row.get("sma_20") is not None and Decimal(str(row["sma_20"])) > 0]
    sma50_rows = [row for row in rows if row.get("sma_50") is not None and Decimal(str(row["sma_50"])) > 0]
    above20 = sum(1 for row in sma20_rows if Decimal(str(row["close_price"])) > Decimal(str(row["sma_20"])))
    above50 = sum(1 for row in sma50_rows if Decimal(str(row["close_price"])) > Decimal(str(row["sma_50"])))

    changes = []
    advancers = decliners = unchanged = 0
    sectors = {}
    for row in rows:
        previous = row.get("previous_close")
        close = Decimal(str(row["close_price"]))
        change = None
        if previous is not None and Decimal(str(previous)) > 0:
            change = (close / Decimal(str(previous)) - Decimal("1")) * Decimal("100")
            changes.append(change)
            if change > 0:
                advancers += 1
            elif change < 0:
                decliners += 1
            else:
                unchanged += 1

        code = row.get("sector_code") or "UNCLASSIFIED"
        name = row.get("sector_name") or "Belum diklasifikasikan"
        bucket = sectors.setdefault(code, {"sector_code": code, "sector_name": name, "symbols": 0,
            "changes": [], "advancers": 0, "decliners": 0, "above_sma20": 0, "sma20_count": 0})
        bucket["symbols"] += 1
        if change is not None:
            bucket["changes"].append(change)
            if change > 0:
                bucket["advancers"] += 1
            elif change < 0:
                bucket["decliners"] += 1
        if row.get("sma_20") is not None and Decimal(str(row["sma_20"])) > 0:
            bucket["sma20_count"] += 1
            if close > Decimal(str(row["sma_20"])):
                bucket["above_sma20"] += 1

    coverage_pct = _percent(covered, universe_total)
    above20_pct = _percent(above20, len(sma20_rows))
    above50_pct = _percent(above50, len(sma50_rows))
    if covered < 30 or coverage_pct is None or coverage_pct < Decimal("30") or len(sma20_rows) < 30:
        regime = "INSUFFICIENT_DATA"
    elif above20_pct is not None and above20_pct >= 60 and advancers > decliners:
        regime = "BULLISH"
    elif above20_pct is not None and above20_pct <= 40 and decliners > advancers:
        regime = "BEARISH"
    else:
        regime = "MIXED"

    sector_rows = []
    for bucket in sectors.values():
        sector_changes = bucket.pop("changes")
        sector_rows.append({
            **bucket,
            "average_change_pct": (sum(sector_changes, Decimal("0")) / len(sector_changes)).quantize(Decimal("0.01")) if sector_changes else None,
            "above_sma20_pct": _percent(bucket["above_sma20"], bucket["sma20_count"]),
        })
    sector_rows.sort(key=lambda item: (item["average_change_pct"] is not None, item["average_change_pct"] or Decimal("-999")), reverse=True)

    average_change = (sum(changes, Decimal("0")) / len(changes)).quantize(Decimal("0.01")) if changes else None
    return {
        "signal_date": signal_date,
        "source": source,
        "regime": regime,
        "universe_total": int(universe_total or 0),
        "price_covered_symbols": covered,
        "coverage_pct": str(coverage_pct) if coverage_pct is not None else None,
        "advancers": advancers,
        "decliners": decliners,
        "unchanged": unchanged,
        "average_change_pct": str(average_change) if average_change is not None else None,
        "above_sma20_pct": str(above20_pct) if above20_pct is not None else None,
        "above_sma50_pct": str(above50_pct) if above50_pct is not None else None,
        "sma20_sample": len(sma20_rows),
        "sma50_sample": len(sma50_rows),
        "sectors": [{
            **item,
            "average_change_pct": str(item["average_change_pct"]) if item["average_change_pct"] is not None else None,
            "above_sma20_pct": str(item["above_sma20_pct"]) if item["above_sma20_pct"] is not None else None,
        } for item in sector_rows],
        "method": "issuer_breadth_v1",
        "notes": [
            "Regime dihitung dari breadth emiten, bukan prediksi arah IHSG.",
            "Hanya satu sumber harga dan data maksimum berumur lima hari yang digunakan.",
            "Sektor mengikuti klasifikasi IDX-IC yang sudah disetujui dan tersedia pada waktu acuan.",
            "Jika cakupan harga atau sampel SMA20 kurang dari 30 emiten, atau cakupan di bawah 30% universe, regime dinyatakan tidak cukup data.",
        ],
    }


def market_regime(signal_date=None, source=None):
    """Return point-in-time market breadth and sector participation from stored data only."""
    as_of = signal_date or datetime.now(WIB).date()
    if not source:
        available = {item["id"] for item in repository.available_sources("prices")}
        source = next((candidate for candidate in ("api.co.id", "yahoo.finance") if candidate in available),
            sorted(available)[0] if available else "api.co.id")
    cutoff = signal_point_in_time_cutoff(as_of)
    with get_engine().connect() as connection:
        universe_total = connection.execute(text(
            "SELECT count(*) FROM idx_issuer_universe WHERE is_active=TRUE"
        )).scalar() or 0
        rows = connection.execute(text("""WITH ranked AS (
            SELECT mc.symbol,mc.market_date,mc.close_price,mc.source_timestamp,mc.fetched_at,
                row_number() OVER (PARTITION BY mc.symbol ORDER BY mc.market_date DESC,mc.id DESC) AS rn
            FROM market_close mc
            JOIN idx_issuer_universe u ON u.symbol=mc.symbol AND u.is_active=TRUE
            WHERE mc.source=:source
              AND mc.market_date <= :as_of
              AND mc.market_date >= CAST(:as_of AS date) - INTERVAL '5 days'
              AND mc.source_timestamp <= :cutoff
              AND mc.fetched_at <= :cutoff
        ), latest AS (
            SELECT * FROM ranked WHERE rn=1
        ), previous AS (
            SELECT * FROM ranked WHERE rn=2
        )
        SELECT l.symbol,l.market_date,l.close_price,p.close_price AS previous_close,
               mi.sma_20,mi.sma_50,c.sector_code,c.sector_name
        FROM latest l
        LEFT JOIN previous p ON p.symbol=l.symbol
        LEFT JOIN market_indicator mi ON mi.symbol=l.symbol AND mi.source=:source
            AND mi.market_date=l.market_date AND mi.fetched_at <= :cutoff
            AND mi.calculated_at <= :cutoff
        LEFT JOIN LATERAL (
            SELECT sector_code,sector_name FROM issuer_classification
            WHERE symbol=l.symbol AND classification_system='IDX-IC'
              AND review_status='approved' AND available_at <= :cutoff
              AND effective_from <= l.market_date
              AND (effective_to IS NULL OR effective_to >= l.market_date)
            ORDER BY effective_from DESC,reviewed_at DESC,id DESC LIMIT 1
        ) c ON TRUE
        ORDER BY l.symbol"""), {
            "source": source, "as_of": as_of, "cutoff": cutoff,
        }).mappings().all()
    return summarize_market_regime(rows, universe_total, as_of, source)


def market_coverage(signal_date=None):
    """Return factual issuer-universe, stored-price, and published-signal coverage."""
    as_of = signal_date or datetime.now(WIB).date()
    with get_engine().connect() as connection:
        totals = connection.execute(text("""WITH latest_signal AS (
            SELECT symbol,signal,data_status,
                row_number() OVER (
                    PARTITION BY symbol
                    ORDER BY market_date DESC NULLS LAST,
                        CASE source WHEN 'api.co.id' THEN 1 WHEN 'yahoo.finance' THEN 2 ELSE 3 END,
                        created_at DESC
                ) AS source_rank
            FROM market_signal
            WHERE signal_date=:signal_date
        ), latest_price AS (
            SELECT symbol,max(market_date) AS latest_market_date
            FROM market_close
            GROUP BY symbol
        )
        SELECT
            count(DISTINCT u.symbol) AS universe_total,
            max(u.imported_at) AS universe_imported_at,
            max(u.source_url) AS universe_source_url,
            count(DISTINCT lp.symbol) AS price_covered_symbols,
            count(DISTINCT lp.symbol) FILTER (
                WHERE lp.latest_market_date <= CAST(:signal_date AS date)
                  AND lp.latest_market_date >= CAST(:signal_date AS date) - INTERVAL '5 days'
            ) AS fresh_price_symbols,
            count(DISTINCT lp.symbol) FILTER (
                WHERE lp.latest_market_date > CAST(:signal_date AS date)
            ) AS future_price_symbols,
            count(DISTINCT lp.symbol) FILTER (
                WHERE lp.latest_market_date < CAST(:signal_date AS date) - INTERVAL '5 days'
            ) AS stale_price_symbols,
            count(DISTINCT ls.symbol) AS signal_covered_symbols,
            count(DISTINCT ls.symbol) FILTER (WHERE ls.signal='BUY') AS buy_signal_symbols,
            count(DISTINCT ls.symbol) FILTER (WHERE ls.signal='HOLD') AS hold_signal_symbols,
            count(DISTINCT ls.symbol) FILTER (WHERE ls.signal='SELL') AS sell_signal_symbols,
            count(DISTINCT ls.symbol) FILTER (WHERE ls.data_status='validated' AND ls.signal <> 'NO SIGNAL') AS valid_signal_symbols,
            count(DISTINCT ls.symbol) FILTER (WHERE ls.signal='NO SIGNAL') AS no_signal_symbols
        FROM idx_issuer_universe u
        LEFT JOIN latest_price lp ON lp.symbol=u.symbol
        LEFT JOIN latest_signal ls ON ls.symbol=u.symbol AND ls.source_rank=1
        WHERE u.is_active=TRUE"""), {"signal_date": as_of}).mappings().one()
        sources = connection.execute(text("""SELECT mc.source,
            count(DISTINCT mc.symbol) AS covered_symbols,
            max(mc.market_date) AS latest_market_date,
            max(mc.fetched_at) AS latest_fetched_at
            FROM market_close mc
            JOIN idx_issuer_universe u ON u.symbol=mc.symbol AND u.is_active=TRUE
            GROUP BY mc.source
            ORDER BY mc.source""")).mappings().all()
    total = int(totals["universe_total"] or 0)
    price_covered = int(totals["price_covered_symbols"] or 0)
    signal_covered = int(totals["signal_covered_symbols"] or 0)
    return {
        "signal_date": as_of,
        "universe_total": total,
        "universe_imported_at": totals["universe_imported_at"],
        "universe_source_url": totals["universe_source_url"],
        "price_covered_symbols": price_covered,
        "price_missing_symbols": max(0, total - price_covered),
        "fresh_price_symbols": int(totals["fresh_price_symbols"] or 0),
        "stale_price_symbols": int(totals["stale_price_symbols"] or 0),
        "future_price_symbols": int(totals["future_price_symbols"] or 0),
        "signal_covered_symbols": signal_covered,
        "signal_missing_symbols": max(0, total - signal_covered),
        "buy_signal_symbols": int(totals["buy_signal_symbols"] or 0),
        "hold_signal_symbols": int(totals["hold_signal_symbols"] or 0),
        "sell_signal_symbols": int(totals["sell_signal_symbols"] or 0),
        "valid_signal_symbols": int(totals["valid_signal_symbols"] or 0),
        "no_signal_symbols": int(totals["no_signal_symbols"] or 0),
        "sources": [dict(row) for row in sources],
    }


def publish_daily(symbols=None, sources=None, signal_date=None):
    """Persist one daily decision per active issuer using its freshest eligible source."""
    as_of = signal_date or datetime.now(WIB).date()
    default_source = sources[0] if sources else "api.co.id"
    point_in_time_cutoff = signal_point_in_time_cutoff(as_of)
    with get_engine().connect() as connection:
        pairs = connection.execute(text("""SELECT u.symbol,
            COALESCE((
                SELECT mc.source
                FROM market_close mc
                WHERE mc.symbol=u.symbol
                  AND mc.market_date <= :as_of
                  AND mc.source_timestamp <= :available_by
                  AND mc.fetched_at <= :available_by
                  AND (CAST(:sources AS text[]) IS NULL OR mc.source=ANY(:sources))
                GROUP BY mc.source
                ORDER BY max(mc.market_date) DESC,
                    CASE mc.source WHEN 'api.co.id' THEN 1 WHEN 'yahoo.finance' THEN 2 ELSE 3 END,
                    mc.source
                LIMIT 1
            ), :default_source) AS source
            FROM idx_issuer_universe u
            WHERE u.is_active=TRUE
              AND (CAST(:symbols AS text[]) IS NULL OR u.symbol=ANY(:symbols))
            ORDER BY u.symbol"""), {
                "default_source": default_source,
                "symbols": list(symbols) if symbols else None,
                "sources": list(sources) if sources else None,
                "as_of": as_of,
                "available_by": point_in_time_cutoff,
            }).all()

    from app.modules.news.repository import load_market_news_contexts
    news_contexts = load_market_news_contexts(
        [symbol for symbol, _ in pairs], as_of, available_by=point_in_time_cutoff
    )
    published = []
    with get_engine().begin() as connection:
        for symbol, source in pairs:
            item = evaluate_symbol(symbol, source, as_of, news_contexts.get(symbol))
            connection.execute(text("""INSERT INTO market_signal
                (symbol,signal_date,target_date,source,market_date,source_timestamp,signal,score,confidence,data_status,rationale,risk_notes)
                VALUES (:symbol,:signal_date,:target_date,:source,:market_date,:source_timestamp,:signal,:score,:confidence,:data_status,
                        CAST(:rationale AS jsonb),CAST(:risk_notes AS jsonb))
                ON CONFLICT (symbol,signal_date,source) DO UPDATE SET
                    target_date=EXCLUDED.target_date, market_date=EXCLUDED.market_date,
                    source_timestamp=EXCLUDED.source_timestamp, signal=EXCLUDED.signal,
                    score=EXCLUDED.score, confidence=EXCLUDED.confidence,
                    data_status=EXCLUDED.data_status, rationale=EXCLUDED.rationale,
                    risk_notes=EXCLUDED.risk_notes, created_at=now()"""), {
                **item, "rationale": json.dumps(item["rationale"], ensure_ascii=False),
                "risk_notes": json.dumps(item["risk_notes"], ensure_ascii=False),
            })
            published.append(item)
    return published


def list_signals(signal_date=None, signal=None, limit=50, offset=0, symbol=None):
    as_of = signal_date or datetime.now(WIB).date()
    with get_engine().connect() as connection:
        rows = connection.execute(text("""WITH ranked AS (
            SELECT symbol,signal_date,target_date,source,market_date,source_timestamp,
                signal,score,NULL::numeric AS confidence,data_status,rationale,risk_notes,created_at,
                row_number() OVER (
                    PARTITION BY symbol
                    ORDER BY market_date DESC NULLS LAST,
                        CASE source WHEN 'api.co.id' THEN 1 WHEN 'yahoo.finance' THEN 2 ELSE 3 END,
                        created_at DESC
                ) AS source_rank
            FROM market_signal
            WHERE signal_date=:signal_date
              AND (CAST(:symbol AS text) IS NULL OR symbol=:symbol)
        )
        SELECT r.symbol,r.signal_date,r.target_date,r.source,r.market_date,r.source_timestamp,
            r.signal,r.score,r.confidence,r.data_status,r.rationale,r.risk_notes,r.created_at,
            u.issuer_name,u.listing_board,u.listing_date,u.listed_shares
        FROM ranked r
        LEFT JOIN idx_issuer_universe u ON u.symbol=r.symbol
        WHERE r.source_rank=1
          AND (CAST(:signal AS text) IS NULL OR r.signal=:signal)
        ORDER BY CASE r.signal WHEN 'BUY' THEN 1 WHEN 'HOLD' THEN 2 WHEN 'SELL' THEN 3 ELSE 4 END,
            r.score DESC NULLS LAST,r.symbol LIMIT :limit OFFSET :offset"""),
            {"signal_date": as_of, "signal": signal, "symbol": symbol, "limit": limit, "offset": offset}).mappings().all()
        return [dict(row) for row in rows]
