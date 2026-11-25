# Katalog taxonomy XBRL IDX

## Tujuan

`scripts.xbrl.catalog_xbrl_taxonomy` membaca ZIP taxonomy lokal untuk membuat katalog konsep dan relasi dari schema/linkbase. Tool ini tidak mengunduh paket, tidak mengekstrak file ke disk, tidak mengakses database, dan tidak menghasilkan mapping fundamental.

IDX mencantumkan IDX Taxonomy 2020 sebagai paket final yang diterbitkan 23 Oktober 2020, berikut sample instance, summary, panduan, daftar akun, formula asersi, dan daftar entry point. Halaman resmi IDX juga menjelaskan delapan kelompok entry point industri. Periksa halaman XBRL resmi dan ketentuan penggunaan sebelum memperoleh atau memproses paket: https://www.idx.co.id/id/perusahaan-tercatat/xbrl

## Cara menjalankan

Simpan ZIP taxonomy resmi yang diperoleh secara sah ke folder lokal. Jangan mengubah isi ZIP. Jalankan dari PowerShell:

```powershell
.\.venv\Scripts\python.exe -m scripts.xbrl.catalog_xbrl_taxonomy .\data\idx-taxonomy-2020.zip --output .\data\taxonomy-catalog.json
```

Nama file di atas contoh lokasi lokal, bukan file yang disediakan atau diverifikasi oleh aplikasi. Jangan mengunggah dokumen filing emiten ke repositori publik.

## Output katalog

Output memuat:
- SHA-256 dan ukuran arsip, jumlah anggota, schema, dan file linkbase.
- Metadata `META-INF/taxonomyPackage.xml` bila tersedia: nama, versi, penerbit, tanggal publikasi, deskripsi, serta entry point dan dokumen entry point yang dinyatakan paket. Setiap dokumen entry point ditampilkan dengan hasil resolusi ke anggota ZIP lokal.
- Referensi `xs:import`, `xs:include`, dan `xs:redefine` menyimpan nilai `schemaLocation` asli serta target anggota ZIP yang berhasil di-resolve.
- Target namespace, referensi import/include/redefine schema.
- Konsep global XSD: QName, namespace, local name, schema ID, type, substitution group, abstract, nillable, period type, dan balance bila dideklarasikan langsung pada appinfo.
- Label berdasarkan bahasa/role serta relasi presentation, calculation, dan definition yang locator-nya dapat di-resolve. Atribut arc disimpan agar urutan, bobot, preferred label, targetRole, contextElement, closed, usable, dan atribut relevan lain tetap dapat diaudit.
- Petunjuk konsep dimensi/hypercube/domain dari substitution group dan `typedDomainRef` bila tersedia pada deklarasi XSD.
- Relationship set dikelompokkan berdasarkan jenis relasi, extended link role, dan arcrole; setiap arc tetap menyimpan atribut aslinya.
- Konsep dimension/hypercube/domain dikenali memakai QName substitutionGroup yang telah di-resolve ke namespace XBRL Dimensions, bukan sekadar teks prefix.
- `typedDomainRef` di-resolve setelah seluruh schema diindeks menggunakan path anggota ZIP lengkap agar ID schema bernama sama tidak tertukar.
- Standard XBRL Dimensions arcs (`all`, `notAll`, `hypercube-dimension`, `dimension-domain`, `domain-member`, `dimension-default`) diklasifikasikan terpisah dengan status resolusi endpoint.
- Jaringan dimensi menyelesaikan arc efektif berdasarkan `priority` dan `use=prohibited`, lalu menelusuri `targetRole` dari hypercube ke dimensi, domain, dan member. Hasil mencakup jalur hypercube-dimension dan dimension-member.
- Bila ZIP berisi XBRL instance XML, context diekstrak secara read-only: identifier entitas, periode instant/duration, explicit dimensions, typed dimensions, serta segment/scenario. QName pada `dimension` dan explicit member di-resolve memakai namespace instance.
- Pemeriksaan struktural context melaporkan dimensi duplikat, konsep yang bukan dimension, explicit member yang tidak ditemukan pada jaringan domain/member, default member yang dilaporkan eksplisit, serta kecocokan root typed member dengan `typedDomainRef` bila metadata tersedia.
- Kandidat entry point berdasarkan nama file tetap hanya petunjuk. Metadata entry point dari taxonomy package ditampilkan terpisah dan menjadi sumber deklarasi paket, tetapi tetap perlu diverifikasi.

## Batasan penting

- ZIP dibaca langsung; tidak ada path extraction. Batas arsip 250 MiB, anggota 50 MiB, total ukuran tidak terkompresi 500 MiB, dan 20.000 anggota.
- DTD/entity ditolak oleh defusedxml. Tidak ada HTTP, schema fetch, atau linkbase fetch.
- Resolver locator hanya menerima URI relatif yang menunjuk anggota ZIP lokal dan ID schema yang tepat; URI eksternal, query, path keluar arsip, dan target yang tidak ditemukan tidak diikuti.
- Referensi dokumen entry point dan `schemaLocation` juga hanya di-resolve ke anggota ZIP lokal; nilai asli tetap disimpan agar keputusan resolusi dapat diaudit.
- QName lexical untuk atribut `type` dan `substitutionGroup` di-resolve menggunakan deklarasi namespace root schema; nilai lexical asli tetap dipertahankan.
- Katalog belum menafsirkan seluruh XBRL specification. Penangkapan atribut dimensi masih berupa metadata mentah; traversal `targetRole`, validasi hypercube/dimension applicability, typed-domain schema semantics, custom arcrole, formula, table linkbase, dan seluruh aturan taxonomy package belum dinormalisasi.
- QName pada atribut XSD/linkbase lain yang belum didukung dapat tetap memerlukan resolusi khusus.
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
