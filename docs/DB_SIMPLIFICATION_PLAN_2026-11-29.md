# Penyederhanaan database 29 November 2026

Status terbaru: revision041_unified_market_signal, **41 tabel**. Panduan aktif:
[DATABASE_STRUCTURE.md](DATABASE_STRUCTURE.md). Bagian audit/migration037-040
di bawah merupakan catatan tahap sebelumnya.

Audit aktual read-only pada revision `037_shared_bei_history`: 43 tabel publik.
Sesudah permintaan penyimpanan SQL, migration additive038_formula menambah satu
tabel formula; total menjadi44. Audit43 di bawah adalah kondisi sebelum penambahan.
Inventaris jumlah baris, pemakai runtime app/scripts dan constraint masuk/keluar:
[DB_TABLE_DEPENDENCIES_2026-11-29.json](DB_TABLE_DEPENDENCIES_2026-11-29.json).
Jumlah kosong saja bukan bukti tabel tidak dipakai.

## Penghapusan selesai: migration040

| Tabel | Baris saat audit | Pemakai runtime | Dampak |
| --- | ---: | --- | --- |
| xbrl_fact | 0 | Tidak ditemukan | Penyimpanan fakta mentah yang belum dihubungkan ke parser |
| xbrl_document | 0 | Tidak ditemukan | Penyimpanan dokumen yang belum dihubungkan ke parser |

Parser dan katalog XBRL lokal tetap bekerja melalui file. `stock_fundamental`
adalah penyimpanan fundamental aktif dan tetap dipertahankan. Penghapusan ini
tidak menonaktifkan parser, tetapi ingestion DB XBRL mendatang perlu migrasi baru.

Backup PostgreSQL format custom telah dibuat:
`data/backups/unused_xbrl_before_cleanup_20261129T030604Z.dump` (8.972 byte).
Backup mencakup schema, data, index, constraint dan sequence milik kedua tabel.
Simpan backup lokal; jangan commit artifact database.

Atas instruksi pengguna untuk menyederhanakan dan menghapus tabel yang tidak
terpakai, rencana ini diterapkan melalui
[migration040](../migrations/versions/040_remove_unused_xbrl.py).
Audit ulang sebelum eksekusi: kedua tabel tetap kosong, tidak ada consumer
runtime dan FK hanya xbrl_fact -> xbrl_document.

Backup baru: `data/backups/unused_xbrl_before_cleanup_20261129T033942Z.dump`
(8.972 byte); katalog pg_restore --list berhasil dibaca dan berisi kedua tabel.
Migration mengambil lock eksklusif timeout5s, memeriksa kosong ulang, lalu drop
fact sebelum document tanpa CASCADE. Database lokal kini revision040 dan42 tabel
(sebelumnya44); semua jumlah baris tabel lain tidak berubah. Bukti sebelum dan
sesudah: [DB_CLEANUP_2026-11-29.json](DB_CLEANUP_2026-11-29.json).

Rollback schema tersedia melalui `alembic downgrade 039_shared_formulas`:
membuat ulang kedua tabel, index dan constraints. Downgrade tidak dijalankan
pada database aplikasi. Backup adalah sumber restore bila diperlukan; jangan
menimpa data baru saat restore. Pengujian otomatis/integrasi masih menunggu
persetujuan eksplisit pengguna. Verifikasi operasi di atas bukan test suite.

## Tabel yang dipertahankan

- `bei_eod_summary`: 209.184 observasi unik kode/tanggal/sumber. Ini histori 218
  sesi, bukan duplikasi master saham. Mengemas semua sesi ke JSON per kode
  memperberat filter tanggal, constraint, update dan indeks; tidak dilakukan.
- `idx_issuer_universe`: 945 emiten aktif; identitas emiten berbeda dari harga harian.
- `bei_price_history`: view biasa query bersama, tanpa salinan data.
- `market_signal`: satu penyimpanan sinyal setelah041;1890 arsip (is_current=false)
  dan945 hasil terkini (is_current=true). market_signal_current sudah digabung
  dan dihapus, dengan fingerprint konten sebelum/sesudah sama. API filter tanggal
  tetap didukung; publikasi BEI memperbarui current tanpa menambah arsip harian.
- `market_close`: 241 observasi IHSG; semantik indeks/provenance berbeda dari saham BEI.
- `market_indicator`, backtest, model, berita, kalender, klasifikasi, fundamental,
  checkpoint dan provider usage: meskipun kosong, masih dirujuk fitur/layanan.
- Identitas, permission, pengaturan, ledger paper/portofolio, audit, trailing state
  dan trailing history: memiliki kebutuhan isolasi, rekonsiliasi atau riwayat berbeda.
  Tidak digabung hanya demi mengurangi jumlah tabel.

## Pekerjaan lanjutan yang memiliki batasan

- Backtest BEI: histori memiliki waktu impor tetapi tidak memiliki waktu publikasi
  sumber. Jangan mengisi timestamp historis buatan untuk meloloskan guard
  point-in-time. Simulasi rekonstruksi historis memerlukan mode/kontrak yang jelas
  dan persetujuan; form simulasi baru tetap belum tersedia.
- Test transaksi/concurrency database masih memerlukan DB `_test` terisolasi;
  konfigurasi test DB dinonaktifkan sesuai keputusan sebelumnya. Database aplikasi
  tidak dipakai untuk test mutasi.
- Scheduler harian belum diaktifkan; tombol manual tetap tersedia dan guard
  satu publikasi per hari WIB tetap berlaku.


## Rencana penggabungan041: satu tabel sinyal

Pengguna mengizinkan penggabungan data ke tabel yang ada untuk mengurangi
jumlah tabel. market_signal_current dan market_signal memiliki kolom yang sama,
tanpa incoming FK. Rencana: tambah is_current pada market_signal, simpan semua
arsip sebagai false dan salin seluruh current sebagai true. ID internal current
boleh dialokasikan ulang (bukan bagian respons API dan tanpa incoming FK).
Tidak menghapus salah satu versi ketika tanggal/saham/sumber beririsan.

Unique index parsial memisahkan kunci arsip (symbol,signal_date,source) dan
current (symbol,source); publikasi BEI tetap upsert current tanpa pertumbuhan
snapshot harian. Dua formula signals/coverage di-update melalui trigger audit.
Migrasi menolak SQL custom yang belum direview, publikasi paralel, mismatch
count/content dan dependency DROP yang tidak dikenal. Tidak memakai CASCADE.
Backup custom PostgreSQL mencakup seluruh DB sebelum eksekusi; katalog backup
diperiksa. Setelah penggabungan, periksa fingerprint seluruh isi sinyal (tanpa
ID), jumlah tabel lain, total/current/archive dan versi formula.

Downgrade041 memisahkan current kembali dengan schema/index semula lalu
mengembalikan SQL formula melalui audit; menolak SQL custom baru. Downgrade
belum dijalankan. Koordinasikan deployment kode dan schema pada maintenance
window; writer lama mengharapkan dua tabel dan tidak kompatibel dengan041.
Endpoint/filter/hasil API tetap sama. Pengujian otomatis menunggu izin eksplisit.

Penerapan041 selesai lokal:42 menjadi41 tabel,2835 baris sinyal utuh (1890 arsip/945 current); fingerprint konten sama dan count tabel lain tidak berubah. Bukti: [DB_SIGNAL_MERGE_2026-11-29.json](DB_SIGNAL_MERGE_2026-11-29.json). Backup seluruh DB tercatat dalam artefak tersebut.
