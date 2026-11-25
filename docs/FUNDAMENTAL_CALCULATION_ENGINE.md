# Fundamental Calculation Engine (Review Only)

## Tujuan

`scripts.research.calculate_fundamental_metrics` menghitung kandidat rasio dari observasi fundamental kanonis yang telah memiliki approval terpisah. Ini bukan importer produksi, bukan scoring, dan bukan sinyal BUY/HOLD/SELL.

## Input

Semua input JSON lokal, tanpa data contoh yang menyamar sebagai data pasar:

- Observations: `schema_version=1`, `observations[]`. Setiap observasi harus memiliki `observation_id`, symbol, metric, value, unit, period_type, period_start/period_end sesuai jenis periode, report_scope, source, source_url, filing_ref, file_sha256, available_at, fetched_at, currency bila relevan.
- Approval manifest: `schema_version=1`, `approvals[]`, dengan observation_id, status `approved`, reviewer, approved_at, evidence, serta kecocokan persis `file_sha256`, `filing_ref`, `metric`, `value`, dan `available_at` terhadap observasi.
- Sector profiles: `schema_version=1`, `issuers[]`, dengan symbol, sector_profile, dan review_status `approved`.
- Market prices: `schema_version=1`, `prices[]`, dengan symbol, close, observed_at, dan share_basis untuk valuasi per saham.

Approval dan klasifikasi adalah register bukti yang dikelola reviewer. Program memeriksa konsistensi struktural, bukan mengautentikasi bukti eksternal.

## Perintah PowerShell

```powershell
.\.venv\Scripts\python.exe -m scripts.research.calculate_fundamental_metrics .\data\approved-observations.json .\data\observation-approvals.json .\data\issuer-sector-profiles.json .\data\market-prices.json --as-of 2026-11-25T16:00:00+07:00 --output .\data\fundamental-calculation-review.json
```

Tanggal as-of di atas hanya format perintah, bukan data atau rekomendasi.

## Perhitungan dan batasannya

- ROE: laba bersih dibanding ekuitas. Implementasi review harus memakai ekuitas rata-rata awal/akhir periode; jika salah satu titik tidak tersedia, tidak menghasilkan kandidat.
- DER: total liabilitas / ekuitas untuk profil non-bank yang diizinkan. Banking, insurance, dan securities diblokir dari DER generik karena struktur liabilitas dan modal berbeda.
- Revenue/earnings growth: hanya membandingkan periode durasi dengan panjang, report scope, dan mata uang yang sama serta interval yang bersebelahan. Angka negatif tetap perlu interpretasi.
- PER: harga penutupan / EPS; basis saham harus cocok.
- PBV: harga penutupan / nilai buku per saham; basis saham harus cocok.

Tidak ada konversi mata uang/unit, annualisasi, TTM, penyesuaian stock split, agregasi laporan, atau pemilihan restatement otomatis. Nilai per saham yang belum memiliki share basis konsisten tidak dipakai.

## Pengaman

- Observasi tanpa approval eksplisit diabaikan.
- Timestamp wajib timezone dan harus tersedia pada waktu as-of; harga pasar setelah as-of diabaikan.
- Approval diikat ke nilai dan provenance observasi agar approval lama tidak otomatis menyetujui perubahan nilai atau filing.
- Ambiguitas nilai pada identitas periode yang sama tidak dipilih diam-diam.
- Setiap kandidat mempertahankan observation IDs, filing references, SHA-256, dan available_at.
- Semua output berstatus `needs_human_review` dan `runtime_eligible=false`.
- Tidak ada database, jaringan, provider, importer, migration, atau trading signal.

Belum ada test, lint, build, atau migration yang dijalankan.
