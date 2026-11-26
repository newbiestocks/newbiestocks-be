"""Baseline logistic research model with point-in-time samples and walk-forward evaluation."""
import math
from datetime import datetime, time, timedelta, timezone

JAKARTA = timezone(timedelta(hours=7))
HORIZON = 5
FEATURE_VERSION = "close_features_v2"
FEATURES = ["return_5", "return_20", "sma_5_over_20"]


def next_midnight(day):
    return datetime.combine(day + timedelta(days=1), time.min, tzinfo=JAKARTA).astimezone(timezone.utc)


def make_samples(rows, cutoff):
    """Features use only information available at decision time; labels must mature by cutoff."""
    samples = []
    for index in range(20, len(rows) - HORIZON):
        current = rows[index]
        target = rows[index + HORIZON]
        if target["source_timestamp"] > cutoff or target["fetched_at"] > cutoff:
            continue
        if target["source_timestamp"] < next_midnight(target["market_date"] - timedelta(days=1)):
            continue
        decision = next_midnight(current["market_date"])
        window = rows[index - 20:index + 1]
        if any(row["source_timestamp"] > decision or row["fetched_at"] > decision for row in window):
            continue
        if any(row["source_timestamp"] < next_midnight(row["market_date"] - timedelta(days=1)) for row in window):
            continue
        values = [float(row["close_price"]) for row in window]
        if any(value <= 0 or not math.isfinite(value) for value in values):
            continue
        last = values[-1]
        features = [
            last / values[-6] - 1,
            last / values[0] - 1,
            (sum(values[-5:]) / 5) / (sum(values[-20:]) / 20) - 1,
        ]
        label = int(float(target["close_price"]) > float(current["close_price"]))
        samples.append({
            "date": str(current["market_date"]),
            "label_date": str(target["market_date"]),
            "features": features,
            "label": label,
        })
    return samples


def sigmoid(value):
    value = max(-30.0, min(30.0, value))
    return 1.0 / (1.0 + math.exp(-value))


def _fit_logistic(train, epochs=300, learning_rate=0.05, regularization=0.001):
    dimensions = len(FEATURES)
    means = [sum(row["features"][j] for row in train) / len(train) for j in range(dimensions)]
    scales = []
    for j in range(dimensions):
        variance = sum((row["features"][j] - means[j]) ** 2 for row in train) / len(train)
        scales.append(math.sqrt(variance) if variance > 1e-24 else 1.0)

    def normalize(row):
        return [(row["features"][j] - means[j]) / scales[j] for j in range(dimensions)]

    normalized = [(normalize(row), row["label"]) for row in train]
    weights = [0.0] * dimensions
    bias = 0.0
    for _ in range(epochs):
        grad = [0.0] * dimensions
        bias_grad = 0.0
        for features, label in normalized:
            difference = sigmoid(sum(weights[j] * features[j] for j in range(dimensions)) + bias) - label
            bias_grad += difference
            for j in range(dimensions):
                grad[j] += difference * features[j]
        bias -= learning_rate * bias_grad / len(normalized)
        for j in range(dimensions):
            weights[j] -= learning_rate * (grad[j] / len(normalized) + regularization * weights[j])
    return {
        "features": FEATURES,
        "means": means,
        "scales": scales,
        "weights": weights,
        "bias": bias,
        "epochs": epochs,
        "learning_rate": learning_rate,
        "regularization": regularization,
        "label_horizon_observations": HORIZON,
    }


def _predict(artifact, row):
    values = [
        (row["features"][j] - artifact["means"][j]) / artifact["scales"][j]
        for j in range(len(FEATURES))
    ]
    return sigmoid(sum(artifact["weights"][j] * values[j] for j in range(len(FEATURES))) + artifact["bias"])


def _evaluate(artifact, train, test):
    predictions = [(_predict(artifact, row), row["label"]) for row in test]
    tp = sum(1 for score, label in predictions if score >= 0.5 and label == 1)
    tn = sum(1 for score, label in predictions if score < 0.5 and label == 0)
    fp = sum(1 for score, label in predictions if score >= 0.5 and label == 0)
    fn = sum(1 for score, label in predictions if score < 0.5 and label == 1)
    accuracy = (tp + tn) / len(test)
    brier = sum((score - label) ** 2 for score, label in predictions) / len(test)
    positives = sum(row["label"] for row in train)
    majority = int(positives >= len(train) / 2)
    baseline_accuracy = sum(int(row["label"] == majority) for row in test) / len(test)
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    specificity = tn / (tn + fp) if tn + fp else None
    balanced_accuracy = (recall + specificity) / 2 if recall is not None and specificity is not None else None
    f1 = (2 * precision * recall / (precision + recall)) if precision is not None and recall is not None and precision + recall else None
    return {
        "test_samples": len(test),
        "accuracy": round(accuracy, 6),
        "brier_uncalibrated": round(brier, 6),
        "majority_baseline_accuracy": round(baseline_accuracy, 6),
        "precision_positive": round(precision, 6) if precision is not None else None,
        "recall_positive": round(recall, 6) if recall is not None else None,
        "specificity_negative": round(specificity, 6) if specificity is not None else None,
        "balanced_accuracy": round(balanced_accuracy, 6) if balanced_accuracy is not None else None,
        "f1_positive": round(f1, 6) if f1 is not None else None,
        "confusion_matrix": {"true_positive": tp, "true_negative": tn, "false_positive": fp, "false_negative": fn},
        "calibration": "not_calibrated",
    }


def walk_forward_validate(samples):
    """Expanding-window folds; each training fold is purged by the forward label horizon."""
    boundaries = [int(len(samples) * fraction) for fraction in (0.50, 0.65, 0.80, 0.95)]
    folds = []
    for fold_index in range(3):
        start_index, end_index = boundaries[fold_index], boundaries[fold_index + 1]
        if end_index <= start_index:
            continue
        test = samples[start_index:end_index]
        if not test:
            continue
        first_test_date = test[0]["date"]
        train = [row for row in samples[:start_index] if row["label_date"] < first_test_date]
        if len(train) < 60 or len(test) < 20 or len({row["label"] for row in train}) < 2 or len({row["label"] for row in test}) < 2:
            folds.append({
                "fold": fold_index + 1,
                "status": "skipped_insufficient_or_single_class",
                "train_samples": len(train),
                "test_samples": len(test),
            })
            continue
        artifact = _fit_logistic(train)
        evaluation = _evaluate(artifact, train, test)
        folds.append({
            "fold": fold_index + 1,
            "status": "evaluated",
            "train_start": train[0]["date"],
            "train_end": train[-1]["date"],
            "last_train_label_date": train[-1]["label_date"],
            "test_start": test[0]["date"],
            "test_end": test[-1]["date"],
            **evaluation,
        })
    evaluated = [fold for fold in folds if fold["status"] == "evaluated"]
    if evaluated:
        total = sum(fold["test_samples"] for fold in evaluated)
        weighted_accuracy = sum(fold["accuracy"] * fold["test_samples"] for fold in evaluated) / total
        weighted_brier = sum(fold["brier_uncalibrated"] * fold["test_samples"] for fold in evaluated) / total
        weighted_baseline = sum(fold["majority_baseline_accuracy"] * fold["test_samples"] for fold in evaluated) / total
    else:
        weighted_accuracy = weighted_brier = weighted_baseline = None
    beats_baseline = bool(evaluated) and weighted_accuracy is not None and weighted_baseline is not None and weighted_accuracy > weighted_baseline
    return {
        "method": "expanding_window_with_horizon_purge",
        "fold_count": len(folds),
        "evaluated_fold_count": len(evaluated),
        "out_of_fold_samples": sum(fold["test_samples"] for fold in evaluated),
        "weighted_accuracy": round(weighted_accuracy, 6) if weighted_accuracy is not None else None,
        "weighted_brier_uncalibrated": round(weighted_brier, 6) if weighted_brier is not None else None,
        "weighted_majority_baseline_accuracy": round(weighted_baseline, 6) if weighted_baseline is not None else None,
        "beats_majority_baseline": beats_baseline,
        "folds": folds,
        "status": "research_review_only" if len(evaluated) >= 2 and beats_baseline else "no_demonstrated_edge" if len(evaluated) >= 2 else "insufficient_walk_forward_evidence",
    }


def deployment_gate(walk_forward):
    """Explicitly block research baselines from production until evidence is complete."""
    evaluated_folds = int(walk_forward.get("evaluated_fold_count") or 0)
    beats_baseline = walk_forward.get("beats_majority_baseline") is True
    checks = {
        "minimum_walk_forward_folds": evaluated_folds >= 2,
        "beats_majority_baseline": beats_baseline,
        "probability_calibrated": False,
        "transaction_costs_and_slippage_evaluated": False,
        "cross_symbol_validation": False,
        "market_regime_validation": False,
        "production_monitoring_established": False,
    }
    reasons = [name for name, passed in checks.items() if not passed]
    return {
        "eligible": False,
        "status": "blocked_research_only",
        "checks": checks,
        "blocking_reasons": reasons,
        "note": "Baseline logistic ini hanya untuk riset. Tidak dapat dipromosikan menjadi model sinyal produksi dari evaluasi satu simbol tanpa kalibrasi dan validasi biaya.",
    }


def fit(rows, cutoff):
    samples = make_samples(rows, cutoff)
    if len(samples) < 100:
        raise ValueError("Minimal 100 sampel point-in-time dengan label matang diperlukan")
    split = int(len(samples) * 0.8)
    test = samples[split:]
    first_test_date = test[0]["date"]
    train = [sample for sample in samples[:split] if sample["label_date"] < first_test_date]
    if len(train) < 60 or len(test) < 20:
        raise ValueError("Sampel train/test setelah purge tidak mencukupi")
    if len({sample["label"] for sample in train}) < 2 or len({sample["label"] for sample in test}) < 2:
        raise ValueError("Train dan test masing-masing membutuhkan dua kelas label")
    artifact = _fit_logistic(train)
    holdout = _evaluate(artifact, train, test)
    walk_forward = walk_forward_validate(samples)
    evaluation = {
        "train_samples": len(train),
        "test_samples": len(test),
        "train_start": train[0]["date"],
        "train_end": train[-1]["date"],
        "last_train_label_date": train[-1]["label_date"],
        "test_start": test[0]["date"],
        "test_end": test[-1]["date"],
        "test_last_label_date": test[-1]["label_date"],
        **holdout,
        "walk_forward": walk_forward,
        "deployment_gate": deployment_gate(walk_forward),
        "validation": "single_time_holdout_with_purge_plus_expanding_walk_forward",
        "deployment": "research_only",
        "limitations": "Label kenaikan lima observasi tanpa fee; satu simbol/sumber; probabilitas belum dikalibrasi; belum ada validasi lintas emiten, regime, atau biaya eksekusi. Tidak untuk rekomendasi.",
    }
    return artifact, evaluation


def make_live_features(rows, as_of):
    """Build one unlabelled feature vector from bars already available at the as-of timestamp."""
    if len(rows) < 21:
        raise ValueError("Minimal 21 candle historis yang tersedia pada as_of diperlukan")
    selected = rows[-21:]
    for row in selected:
        if row["source_timestamp"] > as_of or row["fetched_at"] > as_of:
            raise ValueError("Ada candle yang belum tersedia pada waktu acuan")
        if row["source_timestamp"] < next_midnight(row["market_date"] - timedelta(days=1)):
            raise ValueError("Timestamp sumber tidak sesuai dengan tanggal candle")
    values = [float(row["close_price"]) for row in selected]
    if any(value <= 0 or not math.isfinite(value) for value in values):
        raise ValueError("Candle memiliki harga tidak valid")
    last = values[-1]
    features = [
        last / values[-6] - 1,
        last / values[0] - 1,
        (sum(values[-5:]) / 5) / (sum(values[-20:]) / 20) - 1,
    ]
    return selected[-1], features


def preview_probability(artifact, features):
    """Return uncalibrated research probability; never maps it to a trading signal."""
    if artifact.get("features") != FEATURES or len(features) != len(FEATURES):
        raise ValueError("Feature version model tidak cocok")
    means, scales, weights = artifact.get("means"), artifact.get("scales"), artifact.get("weights")
    if not (len(means) == len(scales) == len(weights) == len(FEATURES)):
        raise ValueError("Artifact model tidak lengkap")
    normalized = []
    for value, mean, scale in zip(features, means, scales):
        if not all(math.isfinite(float(item)) for item in (value, mean, scale)) or float(scale) <= 0:
            raise ValueError("Artifact atau fitur mengandung angka tidak valid")
        normalized.append((float(value) - float(mean)) / float(scale))
    score = sum(float(weight) * value for weight, value in zip(weights, normalized)) + float(artifact["bias"])
    return sigmoid(score)
