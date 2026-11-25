"""Otorisasi metadata model."""
from fastapi import HTTPException
from app.modules.auth import repository as auth_repository
from app.modules.auth import service as auth_service

def authorize(token):
    user = auth_service.current_user(token)
    if not user: raise HTTPException(401, 'Silakan login')
    _, permissions = auth_repository.account_permissions(user['id'])
    if 'model.manage' not in permissions: raise HTTPException(403, 'Anda tidak memiliki izin melihat model')
    return user['id']


def preview(token, model_id, as_of):
    """Preview probabilitas riset; tidak mengaktifkan model atau membuat rekomendasi."""
    import hashlib
    import json
    from datetime import timedelta, timezone
    from app.modules.market.service import authorize as authorize_market
    from . import repository, training

    authorize(token)
    authorize_market(token)
    model = repository.get_model_for_preview(model_id)
    if model is None:
        raise HTTPException(404, "Model tidak ditemukan")
    if model["status"] != "research":
        raise HTTPException(409, "Hanya model berstatus research yang dapat di-preview")
    if model["model_type"] != "logistic_baseline":
        raise HTTPException(422, "Jenis model belum didukung untuk preview")
    if model["feature_version"] != training.FEATURE_VERSION:
        raise HTTPException(409, "Versi fitur model tidak cocok dengan mesin preview saat ini")
    if as_of < model["training_cutoff"]:
        raise HTTPException(422, "Waktu acuan tidak boleh lebih awal dari waktu training model")

    canonical = json.dumps(model["artifact"], sort_keys=True, separators=(",", ":"), allow_nan=False)
    artifact_hash = hashlib.sha256(canonical.encode()).hexdigest()
    if artifact_hash != model["artifact_hash"]:
        raise HTTPException(409, "Hash artifact tidak cocok; preview ditolak")

    rows = repository.load_recent_prices(model["symbol"], model["source"], as_of, limit=21)
    try:
        latest, features = training.make_live_features(rows, as_of)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    local_date = as_of.astimezone(timezone(timedelta(hours=7))).date()
    if (local_date - latest["market_date"]).days > 10:
        raise HTTPException(422, "Harga terakhir terlalu lama untuk preview; perbarui data sumber terlebih dahulu")
    try:
        probability = training.preview_probability(model["artifact"], features)
    except (ValueError, KeyError, TypeError, OverflowError):
        raise HTTPException(409, "Artifact model tidak valid untuk preview") from None

    return {
        "model_id": model["id"],
        "model_version": model["version"],
        "symbol": model["symbol"],
        "source": model["source"],
        "as_of": as_of,
        "latest_market_date": latest["market_date"],
        "latest_source_timestamp": latest["source_timestamp"],
        "latest_fetched_at": latest["fetched_at"],
        "probability_up_5_observations_uncalibrated": round(probability, 6),
        "features": {
            name: round(value, 8)
            for name, value in zip(training.FEATURES, features)
        },
        "artifact_hash": artifact_hash,
        "status": "research_preview_only",
        "interpretation": "Probabilitas model yang belum dikalibrasi; bukan confidence, sinyal, rekomendasi, atau prediksi yang diaktifkan.",
    }


def train_research_model(token, symbol, source, cutoff):
    """Train and persist a point-in-time research artifact; never activate it as a signal."""
    import hashlib
    import json
    from datetime import timezone
    from app.modules.market import repository as market_repository
    from . import repository, training

    authorize(token)
    from app.modules.market.service import authorize as authorize_market
    authorize_market(token)

    symbol = symbol.strip().upper()
    source = source.strip()
    if not symbol or len(symbol) > 16 or not source or len(source) > 100:
        raise HTTPException(422, "Simbol atau sumber data tidak valid")
    if cutoff.utcoffset() is None:
        raise HTTPException(422, "Cutoff wajib memiliki zona waktu")

    rows = repository.load_prices(symbol, source, cutoff)
    if len(rows) < 121:
        raise HTTPException(422, "Riwayat harga belum cukup untuk training point-in-time")
    try:
        artifact, evaluation = training.fit(rows, cutoff)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None

    # Persist only reproducible research artifacts. Model activation and trade signals
    # require a separate approval process and broader cross-sectional validation.
    dataset_payload = [
        {
            "market_date": str(row["market_date"]),
            "close_price": str(row["close_price"]),
            "source_timestamp": row["source_timestamp"].isoformat(),
            "fetched_at": row["fetched_at"].isoformat(),
        }
        for row in rows
    ]
    dataset_hash = hashlib.sha256(
        json.dumps(dataset_payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    artifact_hash = hashlib.sha256(
        json.dumps(artifact, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()
    cutoff_tag = cutoff.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    version = f"logistic-baseline-{symbol.lower()}-{cutoff_tag}"
    repository.save_model({
        "version": version,
        "model_type": "logistic_baseline",
        "symbol": symbol,
        "source": source,
        "feature_version": training.FEATURE_VERSION,
        "cutoff": cutoff,
        "dataset_hash": dataset_hash,
        "artifact_hash": artifact_hash,
        "artifact": artifact,
        "evaluation": evaluation,
    })
    return {
        "version": version,
        "model_type": "logistic_baseline",
        "status": "research",
        "symbol": symbol,
        "source": source,
        "training_cutoff": cutoff,
        "feature_version": training.FEATURE_VERSION,
        "dataset_hash": dataset_hash,
        "artifact_hash": artifact_hash,
        "evaluation": evaluation,
        "interpretation": "Model tersimpan untuk evaluasi riset; belum aktif, belum terkalibrasi, dan tidak menghasilkan sinyal BUY/HOLD/SELL.",
    }
