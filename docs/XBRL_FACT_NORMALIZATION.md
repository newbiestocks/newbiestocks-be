# XBRL Fact Normalization Review

## Tujuan

`scripts.xbrl.review_xbrl_facts` memeriksa kesiapan fakta hasil `scripts.xbrl.parse_xbrl` sebelum pemetaan akun fundamental. Tool membuat ringkasan signature context, unit, periode, accuracy metadata (`decimals`/`precision`), nilai numerik yang sudah berhasil diparse, dan kelompok duplicate facts.

## Cara menjalankan

```powershell
.\\.venv\\Scripts\\python.exe .\-m scripts.xbrl.review_xbrl_facts .\\data\\instance-parsed.json --output .\\data\\fact-normalization-review.json
```

Nama file pada contoh adalah lokasi file lokal milik pengguna, bukan data contoh yang disediakan.

## Prinsip

- Nilai asli `raw_value` tidak diubah dan tidak dibulatkan.
- `numeric_value` hanya dibaca jika parser sudah menghasilkan angka finite.
- Unit signature mempertahankan ekspresi measure parser; tool tidak menebak konversi mata uang, skala, atau ekuivalensi unit.
- Context signature memasukkan entitas, periode, dan dimensi eksplisit/typed yang tersedia.
- Duplicate groups ditandai `needs_review`; nilai identik maupun konflik tidak otomatis dinyatakan valid/invalid.
- Accuracy interval berdasarkan `decimals`/`precision`, duplicate fact XBRL penuh, tuple, language, periodType, dan unit conformance belum diterapkan.

## Batasan

Ini bukan normalizer XBRL penuh atau validasi filing. Jangan gunakan hasil ini untuk menulis `stock_fundamental`, scoring, atau sinyal BUY/HOLD/SELL. Mapping membutuhkan pemeriksaan taxonomy/entry point, sektor, periode fiskal, unit, dimensi, restatement, dan provenance. Tool lokal/read-only, tanpa database dan jaringan. Tidak ada migrasi pada tahap ini; seluruh migrasi tetap ditunda sampai finalisasi proyek.
