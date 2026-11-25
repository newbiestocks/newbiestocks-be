# Unified Stock Scoring (Review Only)

## Tujuan

`scripts.research.unified_stock_scoring` menggabungkan skor fundamental, technical, valuation, dan risk yang telah dihitung oleh upstream engine terpisah. Tool hanya menerapkan policy sektor yang telah disetujui reviewer. Tool tidak menghitung domain score mentah, tidak mengakses database/provider, dan tidak mengirim order.

## Input lokal

1. `domain-scores.json`: `schema_version=1`, `scores[]`. Setiap row memuat `score_id`, `symbol`, `domain` (fundamental/technical/valuation/risk), `score` (0–100), `source_ref`, dan `available_at` timezone-aware.
2. `score-approvals.json`: `schema_version=1`, `approvals[]`. Status harus `approved_for_scoring`, reviewer/evidence/approved_at wajib. Approval terikat persis pada symbol, domain, score, source_ref, available_at.
3. `sector-scoring-policy.json`: `schema_version=1`, `sector_profiles[]`. Tiap profil memerlukan review_status approved, evidence, reviewer, reviewed_at, bobot empat domain (jumlah tepat 1), minimum_weight_coverage, dan thresholds (sell_max, buy_min, minimum_safe_risk_score).
4. `issuer-classifications.json`: `schema_version=1`, `issuers[]`. Symbol harus punya review_status approved, sector_profile, dan evidence.

Tidak disertakan bobot atau threshold sektor bawaan. Pemilik kebijakan harus menyetujui parameter per sektor berdasarkan metodologi yang terdokumentasi; jangan mengisi berdasarkan tebakan.

## Perintah PowerShell

```powershell
.\.venv\Scripts\python.exe -m scripts.research.unified_stock_scoring .\data\domain-scores.json .\data\score-approvals.json .\config\sector-scoring-policy.json .\data\issuer-classifications.json --as-of 2026-11-25T16:00:00+07:00 --output .\data\unified-scoring-review.json
```

Tanggal hanya menunjukkan format timestamp, bukan input pasar.

## Aturan

- Setiap skor domain harus berada di 0–100 dan disetujui secara eksplisit.
- Approval harus cocok dengan payload skor persis; data/approval setelah waktu as-of diabaikan.
- Klasifikasi emiten dan policy scoring sektor harus berstatus approved.
- Skor risk wajib ada; skala risk didefinisikan konsisten: 100 berarti risiko relatif lebih rendah, 0 berarti risiko relatif lebih tinggi.
- Skor komposit memakai bobot domain yang tersedia dan menampilkan weight coverage; tidak menutupi domain yang hilang.
- Jika risk score di bawah minimum aman policy, kandidat BUY/HOLD normal diveto menjadi `SELL_CANDIDATE_RISK_VETO`.
- Label BUY/SELL/HOLD hanya candidate labels berdasarkan threshold policy, bukan sinyal produksi atau saran transaksi.
- Hasil selalu `needs_human_review`, `runtime_eligible=false`.

## Batasan

Belum ada threshold, bobot, atau klasifikasi sektor issuer aktual yang diisi. Tool tidak membuktikan kualitas skor upstream atau kebenaran bukti approval. Belum mengkalibrasi sektor, belum melakukan backtest, dan tidak mengklaim profitabilitas/prediksi. Tidak ada DB, network, order, dummy data, test, lint, build, atau migration.
