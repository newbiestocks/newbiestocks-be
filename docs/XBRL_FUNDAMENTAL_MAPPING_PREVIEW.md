# XBRL Fundamental Mapping Preview

## Tujuan

Tool scripts.xbrl.preview_xbrl_fundamentals menjadi jembatan terkendali dari fakta XBRL yang sudah diparse ke kamus metrik fundamental kanonis. Output hanya kandidat untuk review. Tool tidak mengimpor CSV, menulis stock_fundamental, memperbarui scoring, atau mengaktifkan mapping runtime.

## Input wajib

1. JSON hasil scripts.xbrl.parse_xbrl.
2. Mapping registry yang terikat pada taxonomy fingerprint yang tepat.
3. Taxonomy catalog dari paket dan entry point yang sama.
4. Kamus metrik fundamental kanonis.
5. Kebijakan review akuntansi sektor.
6. Daftar klasifikasi emiten dengan status approved dan tanggal efektif.
7. Daftar persetujuan filing yang dikunci oleh SHA-256 dokumen.

Daftar issuer dan filing adalah evidence register yang dikelola reviewer. Tool hanya memeriksa struktur dan konsistensinya; tool tidak mengautentikasi sumber bukti.

## Persyaratan mapping

Mapping approved harus menunjuk QName persis, memakai metrik yang mengizinkan direct XBRL fact, cocok dengan profil issuer dan tanggal efektif klasifikasi, serta memiliki reviewer, waktu review, bukti kesetaraan akuntansi, bukti klasifikasi issuer, report-scope policy, dan period-alignment policy. Unit dan dimensi harus memakai allowlist exact. Tidak ada konversi unit, fallback dimensi, scaling, atau sign inversion.

Filing harus berstatus approved dan menyertakan filing type, audit status, restatement status, source evidence, SHA-256, periode, report scope, taxonomy version, dan entry point. Klasifikasi issuer juga harus approved dan efektif pada tanggal akhir periode filing.

## Perintah

~~~powershell
.\.venv\Scripts\python.exe -m scripts.xbrl.preview_xbrl_fundamentals .\data\parsed-instance.json .\data\mapping-registry.json .\data\taxonomy-catalog.json .\config\fundamental_metric_dictionary.json .\config\xbrl_sector_accounting_review_policy.json .\data\issuer-classifications.json .\data\filing-approvals.json --output .\data\fundamental-mapping-preview.json
~~~

Semua path adalah input lokal pengguna. Tidak ada data emiten, filing, mapping, atau angka finansial contoh yang disertakan.

## Output dan batas keselamatan

Kandidat menyimpan symbol, metrik kanonis, nilai raw/numeric, unit persis, periode fiskal, context, signature dimensi, decimals/precision, URL sumber, filing reference, SHA-256 dokumen, taxonomy version, entry point, timestamp ketersediaan/pengambilan, serta reviewer dan bukti mapping.

Semua output tetap needs_human_review dan runtime_eligible=false. Aktivasi memerlukan workflow terpisah dan review independen. Tidak ada akses database, migrasi, request jaringan, konversi unit, agregasi, sign inversion, konversi mata uang/skala, pemilihan restatement, atau comparative period otomatis. PER, PBV, ROE, DER, dan growth tidak dapat dipetakan dari satu fakta mentah. Ini preview dengan gate, bukan validator penuh XBRL atau kesetaraan akuntansi.

Tidak ada test, lint, build, atau migration yang dijalankan pada perubahan ini.
