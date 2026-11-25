# IHSG & Market Intelligence Review

## Tujuan

`scripts.research.review_market_intelligence` menghitung ringkasan benchmark pasar, kandidat regime teknikal, market breadth, sector breadth, volume, dan nilai transaksi dari snapshot harian yang disiapkan secara lokal.

Tool tidak mengambil data dari IDX/provider, tidak scraping, tidak mengakses database, dan tidak menghasilkan sinyal transaksi.

## Format input

JSON `schema_version=1`:

- `market_date`: tanggal sesi pasar `YYYY-MM-DD`.
- `benchmark`: `symbol`, `close` tidak dipakai terpisah (nilai penutupan diambil dari history), `history[]` minimal 51 sesi dan berisi `date` serta `close`; wajib ada `source`, `source_url` HTTPS, `source_evidence`, `source_review_status=approved`, `fetched_at`.
- `constituents[]`: `symbol`, `sector`, `close`, `previous_close`, `volume`, `traded_value`, `market_date`, dan metadata provenance/approval sumber yang sama.

Sumber harus memiliki evidence review internal. Script tidak memverifikasi kebenaran approval, klasifikasi sektor, atau hak redistribusi sumber. Jangan memasukkan data jika lisensi/izin penggunaannya belum jelas.

## Perhitungan

- Benchmark: SMA20, SMA50, return 20 sesi, dan volatilitas historis 20 return harian yang dianualisasi dengan akar 252.
- Regime candidate bullish: close > SMA20 > SMA50 dan return 20 sesi positif.
- Regime candidate bearish: close < SMA20 < SMA50 dan return 20 sesi negatif.
- Selain kondisi tersebut: sideways_or_mixed.
- Breadth: advancers, decliners, unchanged, advance/decline ratio, net advancers, persentase breadth.
- Sector breadth: advancers/decliners/unchanged dan net advancers per label sektor.
- Total volume dan traded value dijumlahkan hanya dari constituent rows valid.

## PowerShell

```powershell
.\.venv\Scripts\python.exe -m scripts.research.review_market_intelligence .\data\market-snapshot.json --as-of 2026-11-25T16:00:00+07:00 --output .\data\market-intelligence-review.json
```

Timestamp hanya contoh format, bukan data pasar aktual.

## Batasan

- Regime adalah klasifikasi teknikal sederhana, bukan prediksi atau rekomendasi.
- Breadth hanya mencakup baris konstituen valid yang diberikan; tidak mengklaim cakupan penuh seluruh IDX.
- Label sektor adalah metadata input dan belum divalidasi terhadap klasifikasi resmi.
- Tidak ada penyesuaian corporate action, rekonstruksi universe historis, atau atribusi kausal.
- Belum ada integrasi provider, scheduler, endpoint API, dashboard, atau penyimpanan database.
- Semua output `needs_human_review` dan `runtime_eligible=false`.

Tidak ada data dummy, test, lint, build, atau migration.
