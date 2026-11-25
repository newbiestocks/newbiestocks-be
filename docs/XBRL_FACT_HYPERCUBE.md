# Evaluasi applicability XBRL fact-context-hypercube

## Tujuan

`validate_xbrl_applicability.py` menghubungkan JSON hasil `parse_xbrl.py` dengan JSON katalog dari `catalog_xbrl_taxonomy.py`. Tool ini mengidentifikasi QName fakta sebagai kandidat primary item, mencari relasi `all`/`notAll`, lalu mengevaluasi dimensi context terhadap jalur hypercube-dimension dan dimension-member yang berhasil dibangun katalog.

Tool bersifat lokal dan read-only. Tidak ada request jaringan, koneksi database, penulisan ke tabel fundamental, atau penggunaan data dummy.

## Cara menjalankan

Jalankan parser instance dan katalog taxonomy terlebih dahulu. Contoh nama file berikut hanya placeholder lokasi file lokal yang telah diperoleh secara sah:

```powershell
.\.venv\Scripts\python.exe .\parse_xbrl.py .\data\filing-instance.xml --symbol BBCA --source-url https://example.invalid/filing.xml --available-at 2026-11-25T10:00:00+07:00 --output .\data\instance-parsed.json
.\.venv\Scripts\python.exe .\catalog_xbrl_taxonomy.py .\data\idx-taxonomy-2020.zip --output .\data\taxonomy-catalog.json
.\.venv\Scripts\python.exe .\validate_xbrl_applicability.py .\data\instance-parsed.json .\data\taxonomy-catalog.json --output .\data\fact-applicability.json
```

URL `example.invalid` hanya placeholder dokumentasi dan tidak boleh dipakai sebagai provenance filing sebenarnya. Ganti dengan URL dokumen filing yang benar-benar menjadi sumber file.

## Pemeriksaan

- Fakta dengan context yang tidak terselesaikan ditandai `unresolved_context`.
- QName fakta harus ditemukan pada katalog taxonomy sebelum dianggap primary item yang ter-resolve.
- Relasi `all` dan `notAll` menggunakan binding efektif hasil priority/prohibition katalog, lalu dicocokkan berdasarkan primary item, hypercube, link role, dan targetRole awal.
- Indeks explicit member dan default member dibatasi pada relationship set/link role yang sama agar jalur dari primary item atau role lain tidak tercampur.
- Relasi `notAll` sengaja berstatus unknown/needs_review sampai conjunction dengan constraint `all` yang relevan dievaluasi secara lengkap.
- Context element `segment` atau `scenario` dipakai untuk memilih dimensi context yang relevan.
- Dimensi yang hilang dianggap menggunakan default member bila taxonomy mendeklarasikan default untuk dimensi tersebut.
- Explicit member dibandingkan dengan member pada jaringan dimensi hypercube; member dengan `usable=false` ditolak.
- Hypercube tertutup (`closed=true`) menandai dimensi tambahan pada context element yang sama sebagai invalid.
- Typed member hanya diperiksa keberadaan kontennya di tahap ini; validasi typed-domain lengkap tetap memerlukan pemeriksaan schema.

Status per fakta:
- `structurally_satisfied`: pemeriksaan terbatas yang tersedia tidak menemukan masalah.
- `invalid`: ditemukan pelanggaran struktural yang dapat dipastikan oleh data katalog.
- `needs_review`: bukti relasi, konteks, atau taxonomy belum cukup untuk menyimpulkan.
- `unresolved_context`, `unknown_primary_item`, `no_hypercube_relationship`: prasyarat evaluasi belum tersedia.

## Batasan

Ini bukan validator XBRL penuh. Katalog menerapkan penyaringan priority/prohibition pada kelompok arc yang saat ini dianggap ekuivalen, tetapi belum menjamin seluruh aturan relationship equivalence/effective relationships. Conjunction antar ELR dan `notAll` masih unknown/needs_review; traversal targetRole kompleks, XML Schema typed-domain, duplicate fact, unit/period consistency, accuracy/decimals, formula assertions, atau seluruh XBRL Dimensions conformance belum lengkap. Hasil `structurally_satisfied` bukan sertifikasi bahwa filing valid.

Katalog taxonomy juga harus benar-benar cocok dengan versi dan entry point filing. Jangan menggabungkan instance dari satu versi/entry point dengan katalog yang berbeda. Belum ada paket IDX resmi dan filing nyata yang diverifikasi melalui tool ini; dokumentasi penggunaan tidak menyatakan validasi real-world telah dilakukan.

Output tidak boleh langsung dipakai untuk mengisi `stock_fundamental`, scoring, atau sinyal BUY/HOLD/SELL. Tahap mapping fundamental membutuhkan review konsep, unit, periode, dimensi, cakupan laporan, restatement, dan provenance per sektor.

Tidak ada migrasi baru pada tahap ini. Migrasi yang sudah ada tetap ditunda sampai finalisasi proyek.


## Penguatan effective relationship set

Katalog kini mengeluarkan `hypercube_bindings` dan `effective_dimension_defaults` dari arc dimensi yang lolos penyaringan priority/prohibition. Validator menggunakan binding tersebut untuk menghindari penggunaan binding `all`/`notAll` yang telah disupresi. Indeks member dibatasi pada primary item, link role, hypercube, dan dimension; default member dibatasi pada link role dan dimension.

Relasi `notAll` belum menghasilkan kesimpulan final. Evaluator menandainya unknown karena conjunction dengan relationship `all` terkait belum dimodelkan penuh. Katalog lama tanpa metadata binding efektif tetap dapat dibaca untuk kompatibilitas, tetapi hasilnya tidak dianggap lengkap dan tidak dapat menghasilkan status structurally_satisfied.
