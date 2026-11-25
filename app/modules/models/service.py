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
