"""Baseline logistik riset dengan pemisahan waktu dan jeda label."""
import math
from datetime import datetime, time, timedelta, timezone

JAKARTA = timezone(timedelta(hours=7))
HORIZON = 5
FEATURE_VERSION = 'close_features_v1'
FEATURES = ['return_5', 'return_20', 'sma_5_over_20']

def next_midnight(day):
    return datetime.combine(day + timedelta(days=1), time.min, tzinfo=JAKARTA).astimezone(timezone.utc)

def make_samples(rows, cutoff):
    """Fitur hanya memakai bar yang diketahui saat keputusan; label harus matang saat cutoff."""
    samples = []
    for index in range(20, len(rows) - HORIZON):
        current = rows[index]
        # Label lima observasi berikutnya harus sudah ada ketika training dijalankan.
        target = rows[index + HORIZON]
        if target['source_timestamp'] > cutoff or target['fetched_at'] > cutoff: continue
        if target['source_timestamp'] < next_midnight(target['market_date'] - timedelta(days=1)): continue
        decision = next_midnight(current['market_date'])
        window = rows[index - 20:index + 1]
        if any(row['source_timestamp'] > decision or row['fetched_at'] > decision for row in window): continue
        # Timestamp sumber tidak boleh sebelum tanggal pasar data penutupan.
        if any(row['source_timestamp'] < next_midnight(row['market_date'] - timedelta(days=1)) for row in window): continue
        values = [float(row['close_price']) for row in window]
        if any(value <= 0 or not math.isfinite(value) for value in values): continue
        last = values[-1]
        features = [last / values[-6] - 1, last / values[0] - 1, (sum(values[-5:]) / 5) / (sum(values[-20:]) / 20) - 1]
        label = int(target['close_price'] > current['close_price'])
        samples.append({'date':str(current['market_date']), 'label_date':str(target['market_date']), 'features':features, 'label':label})
    return samples

def sigmoid(value):
    value = max(-30.0, min(30.0, value))
    return 1.0 / (1.0 + math.exp(-value))

def fit(rows, cutoff):
    samples = make_samples(rows, cutoff)
    if len(samples) < 100: raise ValueError('Minimal 100 sampel point-in-time dengan label matang diperlukan')
    split = int(len(samples) * 0.8)
    test = samples[split:]
    first_test_date = test[0]['date']
    # Buang label train yang mencapai awal periode test, agar horizon label tidak tumpang tindih.
    train = [sample for sample in samples[:split] if sample['label_date'] < first_test_date]
    if len(train) < 60 or len(test) < 20: raise ValueError('Sampel train/test setelah purge tidak mencukupi')
    if len({sample['label'] for sample in train}) < 2 or len({sample['label'] for sample in test}) < 2:
        raise ValueError('Train dan test masing-masing membutuhkan dua kelas label')
    dimensions = len(FEATURES)
    means = [sum(row['features'][j] for row in train) / len(train) for j in range(dimensions)]
    scales = []
    for j in range(dimensions):
        variance = sum((row['features'][j] - means[j]) ** 2 for row in train) / len(train)
        scales.append(math.sqrt(variance) if variance > 1e-24 else 1.0)
    def normalize(row): return [(row['features'][j] - means[j]) / scales[j] for j in range(dimensions)]
    normalized = [(normalize(row), row['label']) for row in train]
    weights = [0.0] * dimensions; bias = 0.0
    epochs, learning_rate, regularization = 300, 0.05, 0.001
    for _ in range(epochs):
        grad = [0.0] * dimensions; bias_grad = 0.0
        for features, label in normalized:
            difference = sigmoid(sum(weights[j] * features[j] for j in range(dimensions)) + bias) - label
            bias_grad += difference
            for j in range(dimensions): grad[j] += difference * features[j]
        bias -= learning_rate * bias_grad / len(normalized)
        for j in range(dimensions): weights[j] -= learning_rate * (grad[j] / len(normalized) + regularization * weights[j])
    predictions = [(sigmoid(sum(weights[j] * normalize(row)[j] for j in range(dimensions)) + bias),row['label']) for row in test]
    accuracy = sum(int((score >= 0.5) == bool(label)) for score,label in predictions) / len(test)
    brier = sum((score - label) ** 2 for score,label in predictions) / len(test)
    positives = sum(row['label'] for row in train)
    majority = int(positives >= len(train) / 2)
    baseline_accuracy = sum(int(row['label'] == majority) for row in test) / len(test)
    artifact = {'features':FEATURES,'means':means,'scales':scales,'weights':weights,'bias':bias,'epochs':epochs,'learning_rate':learning_rate,'regularization':regularization,'label_horizon_observations':HORIZON}
    evaluation = {'train_samples':len(train),'test_samples':len(test),'train_start':train[0]['date'],'train_end':train[-1]['date'],'last_train_label_date':train[-1]['label_date'],'test_start':test[0]['date'],'test_end':test[-1]['date'],'test_last_label_date':test[-1]['label_date'],'accuracy':round(accuracy,6),'brier_uncalibrated':round(brier,6),'majority_baseline_accuracy':round(baseline_accuracy,6),'calibration':'not_calibrated','validation':'single_time_holdout_with_purge','deployment':'research_only','limitations':'Label kenaikan lima observasi tanpa fee; data historis per satu simbol/sumber, belum walk-forward atau kalibrasi. Tidak untuk rekomendasi.'}
    return artifact, evaluation
