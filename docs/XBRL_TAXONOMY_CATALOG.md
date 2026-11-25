# Katalog taxonomy XBRL IDX

## Tujuan

`catalog_xbrl_taxonomy.py` membaca ZIP taxonomy lokal untuk membuat katalog konsep dan relasi dari schema/linkbase. Tool ini tidak mengunduh paket, tidak mengekstrak file ke disk, tidak mengakses database, dan tidak menghasilkan mapping fundamental.

IDX mencantumkan IDX Taxonomy 2020 sebagai paket final yang diterbitkan 23 Oktober 2020, berikut sample instance, summary, panduan, daftar akun, formula asersi, dan daftar entry point. Halaman resmi IDX juga menjelaskan delapan kelompok entry point industri. Periksa halaman XBRL resmi dan ketentuan penggunaan sebelum memperoleh atau memproses paket: https://www.idx.co.id/id/perusahaan-tercatat/xbrl

## Cara menjalankan

Simpan ZIP taxonomy resmi yang diperoleh secara sah ke folder lokal. Jangan mengubah isi ZIP. Jalankan dari PowerShell:

```powershell
.\.venv\Scripts\python.exe .\catalog_xbrl_taxonomy.py .\data\idx-taxonomy-2020.zip --output .\data\taxonomy-catalog.json
```

Nama file di atas contoh lokasi lokal, bukan file yang disediakan atau diverifikasi oleh aplikasi. Jangan mengunggah dokumen filing emiten ke repositori publik.

## Output katalog

Output memuat:
- SHA-256 dan ukuran arsip, jumlah anggota, schema, dan file linkbase.
- Target namespace, referensi import/include/redefine schema.
- Konsep global XSD: QName, namespace, local name, schema ID, type, substitution group, abstract, nillable, period type, dan balance bila dideklarasikan langsung pada appinfo.
- Label berdasarkan bahasa/role serta relasi presentation, calculation, dan definition yang locator-nya dapat di-resolve.
- Kandidat entry point berdasarkan nama file; kandidat ini wajib diverifikasi terhadap daftar entry point resmi dan taxonomy package metadata.

## Batasan penting

- ZIP dibaca langsung; tidak ada path extraction. Batas arsip 250 MiB, anggota 50 MiB, total ukuran tidak terkompresi 500 MiB, dan 20.000 anggota.
- DTD/entity ditolak oleh defusedxml. Tidak ada HTTP, schema fetch, atau linkbase fetch.
- Katalog belum menafsirkan seluruh XBRL specification. Locator yang tidak dapat di-resolve tidak dipaksakan menjadi relasi; custom arcrole, formula, table linkbase, typed dimension semantics, dan taxonomy package catalog belum dinormalisasi.
- QName dalam atribut XSD/linkbase tertentu dapat tetap berupa lexical QName; prefix resolution lengkap perlu tahap lanjutan.
- Kandidat entry point bukan keputusan final. Verifikasi schemaRef, taxonomy package metadata, entry point list, taxonomy version, dan namespace sebelum membuat mapping.
- Tidak ada fuzzy mapping akun. Label serupa tidak membuktikan kesamaan definisi, unit, periode, atau konteks.
- Output berstatus `taxonomy_catalog_unreviewed`. Tidak boleh dipakai untuk mengisi `stock_fundamental` atau menghasilkan sinyal BUY/HOLD/SELL.

## Alur review mapping

1. Verifikasi arsip resmi, versi, entry point, hash, dan hak penggunaan.
2. Tinjau label bahasa Indonesia/Inggris, period type, balance, type, presentation tree, calculation weight, dan definition/dimensions.
3. Buat mapping eksplisit per taxonomy version + entry point + namespace + concept QName.
4. Validasi arti, unit, konteks consolidated/standalone, durasi/instant, dimensi, restatement, dan waktu publikasi.
5. Minta review sebelum konsep boleh dikonversi menjadi metrik fundamental. Simpan sumber, filing, aturan konversi, dan jejak review.

Belum ada mapping akun yang disetujui pada tahap ini. Tidak ada data dummy.
