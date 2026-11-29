# Reset data ke BEI dan IHSG

Reset 29 November 2026 dilakukan atas instruksi pengguna: pertahankan data BEI,
Yahoo hanya untuk IHSG, dan akun login. Skema, tabel, view dan kontrak API tetap.

Dipertahankan: bei_eod_summary, idx_issuer_universe, issuer_classification,
market_close khusus source yahoo.finance/symbol ^JKSE, akun/role/permission/sesi,
preferensi tema/notifikasi dan audit akun, Audit Trail, formula dan versi Alembic.
Checkpoint hanya boleh tersisa untuk Yahoo ^JKSE, provider_sync untuk Yahoo.

Dikosongkan: berita, kalender, sinyal/indikator hasil perhitungan, model/backtest,
fundamental, favorit, notifikasi, preferensi sumber, portofolio beserta transaksi,
posisi, mutasi kas dan audit portofolio; paper trading beserta order/posisi serta
trailing state/history. Ini reset dataset yang diminta pengguna, bukan koreksi
posisi melalui penghapusan histori. Audit Trail sistem tetap dipertahankan dan
menyimpan ringkasan reset.

## Pelaksanaan

Script `scripts.database.reset_to_bei_baseline` default dry-run. Inventory tabel
harus persis whitelist; tabel baru menyebabkan abort untuk ditinjau ulang.
`--apply` memerlukan `--backup` custom PostgreSQL dengan katalog terbaca.
Script mengunci semua tabel dalam transaksi dan menyimpan fingerprint agregat
untuk data yang dilindungi; perubahan fingerprint atau baris terlarang tersisa
membatalkan seluruh transaksi. Tidak menggunakan TRUNCATE CASCADE atau mereset
identity/sequence. Tidak memuat data sensitif atau token dalam laporan.

Backup sebelum reset:
`data/backups/before_bei_only_reset_20261129T073531Z.dump` (6.151.283 byte).
Backup mencakup data akun sensitif dan tetap di direktori lokal yang diabaikan Git.

Rencana: `DB_BEI_BASELINE_PLAN_2026-11-29.json`.
Hasil: `DB_BEI_BASELINE_RESET_2026-11-29.json`.

Sesudah reset ada 209.184 baris ringkasan BEI, 945 master emiten dan 241 harga
IHSG Yahoo. Semua tabel yang direncanakan dikosongkan telah diverifikasi nol;
data yang dilindungi cocok fingerprint sebelum/sesudah. Total 3.125 baris dihapus.

## Pemulihan

Pulihkan backup ke database terpisah terlebih dahulu memakai `pg_restore`.
Gunakan konfigurasi/credential lokal; jangan menuliskannya di riwayat command.
Tinjau hasil dan hentikan writer sebelum pemulihan database aplikasi. Restore
langsung dapat menimpa aktivitas sesudah backup, sehingga memerlukan keputusan
operator tersendiri. Script reset tidak menyediakan undo parsial otomatis.

Data dari provider non-BEI dapat muncul lagi bila operator menjalankan impor
berita/kalender secara eksplisit. Reset ini membersihkan isi, bukan mencabut
fitur/provider tersebut. Adapter Yahoo dan CLI sync_market sudah menolak semua
simbol selain ^JKSE. Browser perlu dimuat ulang untuk menghapus cache lama.
