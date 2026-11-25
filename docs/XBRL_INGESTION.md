# Fondasi ingestion XBRL IDX

## Status dan sumber resmi

IDX mempublikasikan IDX Taxonomy 2020, sample instance document, guidebook, daftar akun, informasi versi, dan daftar entry point. Paket taxonomy adalah referensi struktur, bukan bukti bahwa semua laporan emiten tersedia bebas untuk diunduh atau didistribusikan ulang. Verifikasi syarat penggunaan dan sumber dokumen setiap filing sebelum ingest.

Entry point taxonomy IDX 2020 mencakup general, property, infrastructure, financial and sharia, securities, insurance, collective investment contract, dan financing. Karena struktur dan makna akun berbeda, pemetaan konsep harus eksplisit menurut versi taxonomy dan entry point. Jangan menyamakan akun hanya dari label bahasa yang mirip.

## Parser lokal

Parser `scripts.xbrl.parse_xbrl` membaca XBRL instance XML lokal, tidak melakukan HTTP request, tidak mengakses database, dan tidak mengeksekusi taxonomy linkbase. DTD/entity ditolak melalui `defusedxml`. Batas awal: file 100 MiB, 50.000 context, 100 dimensi per context, dan 250.000 fakta.

Contoh pemanggilan PowerShell:

```powershell
.\.venv\Scripts\python.exe -m scripts.xbrl.parse_xbrl .\data\filing.xml --symbol BBCA --source-url "https://alamat-resmi/dokumen-filing" --available-at "2026-10-30T08:00:00+07:00" --taxonomy-version IDX-2020 --entry-point financial_and_sharia --report-scope consolidated --output .\data\parsed\BBCA-filing.json
```

Nilai URL dan waktu di atas hanya placeholder format perintah, bukan dokumen atau waktu publikasi yang nyata. Gunakan URL filing dan timestamp yang benar-benar diverifikasi. Parser hanya menerima instance XML dengan root `xbrl`; Inline XBRL HTML dan paket taxonomy ZIP belum didukung. Context diindeks berdasarkan ID XBRLI yang unik; ID duplikat ditolak, fakta diberi status `resolved`/`unresolved`, dan dimensi XBRLDI mempertahankan lokasi `segment` atau `scenario`. Periode instant, duration, dan forever dibedakan; bentuk periode yang saling bertentangan ditolak. Hasil berstatus `parsed_unmapped`, bukan metrik fundamental yang siap dipakai. Output JSON menyimpan hash file, nama file, namespace konsep, konteks, status resolusi context, periode, dimensi beserta lokasi segment/scenario, unit, decimals/precision, nilai mentah, serta metadata filing.

Parser tidak mengisi `stock_fundamental`, tidak mengubah satuan, tidak menghitung rasio, dan tidak menilai BUY/HOLD/SELL. Fakta yang tidak memiliki context/unit ter-resolve tetap dipertahankan dan ditandai dalam ringkasan.

## Model data dan migrasi

Migrasi `023_xbrl_ingestion` menyiapkan:

- `xbrl_document`: identitas emiten, referensi filing, URL sumber, waktu publikasi (`available_at`), waktu pengambilan (`fetched_at`), versi taxonomy, entry point, lingkup laporan, SHA-256, jumlah fakta, dan status review.
- `xbrl_fact`: QName/namespace/local name, context, entity identifier, periode instant/start/end, dimensi JSONB, unit, decimals/precision, bahasa, nilai mentah, dan nilai numerik bila representasi Decimal aman.

Migrasi ini **belum dijalankan**. Jalankan setelah memeriksa revision database dan membuat backup. Parser saat ini belum menyimpan hasil ke tabel tersebut; penyimpanan database akan menjadi tahap berikutnya setelah hasil parser dan model mapping direview.

## Tahap mapping berikutnya

1. Ambil taxonomy package dan sample instance resmi IDX, catat hash dan versi paket.
2. Bangun katalog konsep dari schema/linkbase: QName, label, data type, period type, balance, substitution group, presentation/calculation relationships, dan dimensi.
3. Susun mapping eksplisit per `taxonomy_version + entry_point + namespace + concept_qname`; jangan gunakan fuzzy matching sebagai keputusan final.
4. Review konteks konsolidasian/tersendiri, periode instant/duration, dimensi, unit, restatement, dan waktu publikasi.
5. Hanya konsep yang telah disetujui yang boleh dikonversi menjadi metrik `stock_fundamental`; simpan referensi dokumen dan aturan konversinya.

Tidak ada data dummy atau mapping akun spekulatif yang ditambahkan pada tahap ini.


## Review periode dan lingkup filing

Sebelum memakai fakta untuk mapping, lengkapi metadata filing dari sumber resmi: jenis annual/interim, periode mulai/akhir, consolidated/standalone, audit status, original/restated, dan bukti lingkup laporan. Gunakan `scripts.xbrl.review_xbrl_filing_scope` sesuai panduan [XBRL_FILING_SCOPE_REVIEW.md](XBRL_FILING_SCOPE_REVIEW.md). Tool memasangkan manifest ke SHA-256 dokumen asli dan hanya membentuk grup kandidat yang sebanding berdasarkan emiten, periode, scope, versi taxonomy, dan entry point. Ia tidak menentukan filing authoritative, tidak menggabungkan annual/interim atau comparative columns, dan tidak mengaktifkan mapping.
