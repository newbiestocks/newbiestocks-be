# Struktur database aktif

Status lokal 29 November 2026: **041_unified_market_signal,41 tabel**.
Ini acuan terkini; laporan037-040 tetap disimpan sebagai riwayat.

## Penyimpanan analisis pasar

| Objek | Isi dan tanggung jawab |
| --- | --- |
| formula | 10 definisi SQL bernama, parameter/kolom tetap dari backend; versi dan audit konfigurasi dalam historyJSONB |
| bei_eod_summary | Histori harga saham BEI, unik simbol/tanggal/sumber |
| bei_price_history | View biasa atas harga BEI, tanpa menyalin data |
| idx_issuer_universe | Master identitas emiten aktif, bukan histori harga |
| market_close | Harga indeks IHSG/sumber kompatibel; provenance dipertahankan |
| market_signal | Semua hasil sinyal, current dan arsip dalam satu tabel |
| market_indicator | Indikator tersimpan yang masih dirujuk layanan |

market_signal berisi 1890 arsip dan 945 current setelah penggabungan041.
is_current=false memakai unique(symbol,signal_date,source); is_current=true
memakai unique(symbol,source). Keduanya berupa unique index parsial. BEI menulis
current dengan upsert, bukan menyimpan snapshot baru setiap hari. Hasil lama
pada tanggal yang sama tetap disimpan terpisah dari current; bukan deduplikasi
berdasarkan tanggal yang berisiko menghapus versi. ID internal boleh berbeda
setelah pemindahan; tidak ada incoming FK atau ID tersebut di respons sinyal.

## Penggabungan dan penghapusan yang selesai

- 040: hapus xbrl_document/xbrl_fact yang kosong dan tanpa consumer runtime,
 setelah backup;44 menjadi 42 tabel. Parser XBRL berbasis file tetap tersedia.
- 041: gabungkan market_signal_current ke market_signal yang sudah ada;
42 menjadi 41 tabel. Tidak membuat tabel pengganti atau view kompatibilitas baru.
 Semua 2835 baris dipertahankan; fingerprint seluruh kolom bisnis cocok.

Bukti: [cleanup040](DB_CLEANUP_2026-11-29.json) dan
[merge041](DB_SIGNAL_MERGE_2026-11-29.json). Backup custom PostgreSQL seluruh DB
sebelum041 tercatat di laporan; katalog berhasil dibaca. Backup disimpan lokal,
bukan untuk commit. Downgrade041 mengembalikan pemisahan schema dan SQL formula;
belum dijalankan pada DB aplikasi. Writer lama memerlukan schema lama: lakukan
upgrade/downgrade kode dan DB pada maintenance window yang sama.

## Batas penyederhanaan saat ini

Tabel personal paper/portofolio, identity/RBAC, setting dan audit masih memiliki
ownership, constraints, serta rekonsiliasi berbeda. Menggabungkan tabel-tabel
tersebut memerlukan desain migrasi per domain, bukan sekadar memindahkan seluruh
isi menjadi JSON. Tabel kosong yang masih dipakai modul tidak dihapus.

Checkpoint per simbol, status provider dan kuota bulanan memiliki kunci serta
pola update berbeda; ketiganya belum digabung. Histori BEI tetap relational agar
query tanggal, cutoff ketersediaan, indeks dan keunikan tetap dapat diperiksa.

Penambahan query analisis SQL mengikuti [FORMULA.md](FORMULA.md): kontrak tetap,
seed migrasi, consumer executor, pengujian setelah izin pengguna. Nama formula
atau SQL bebas tidak diterima dari client; formula shared_market tidak mengambil
alih authorization, user scope, ledger atau deterministic Risk Engine.


Validasi setelah izin pengguna:50test unit backend,1test integrasi PostgreSQL disposable (termasuk downgrade/upgrade, concurrency dan formula) serta60test frontend lulus. Database test memakai schema-only dan fixture sintetis, lalu dihapus. Database aplikasi tidak didowngrade; .env tetap. Runner/prosedur di README.


Status terbaru042_news_relevance:41tabel tetap;formula kini12definisi setelah penambahan news.articles dan news.market-context. Kedua query menyaring relevansi judul sebelum pagination/cutoff context, memakai policy server yang sama dengan ingestion. Tidak ada perubahan/hapus isi arsip news_article.


Schema lokal terbaru043_calendar_automatic:41tabel tetap danformula13definisi. calendar_event memiliki scheduled_date opsional, scheduled_at nullable dengan constraintminimal satu nilai serta index/kunci parsialdate-only. Tidak membuat tabelkalender kedua. Kontrak/pengambilan/rollback dijelaskan di CALENDAR_AUTOMATIC.md.

Schema lokal 044_single_user_role: unique constraint uq_cfg_user_role_user_id pada cfg_user_role mencegah lebih dari satu role per akun. API assignment wajib tepat satu role; create_user memberi User. Permission tetap melalui cfg_role_permission. Upgrade menolak duplikasi lama; downgrade hanya melepas constraint, tidak mengubah assignment/audit. Atas instruksi pengguna, harukaozora@gmail.com telah ditetapkan hanya Super Admin melalui transaksi ber-audit sebelum upgrade044; tidak ada akun multi-role tersisa.

Audit Trail menggunakan role_audit yang sudah ada, action request_activity dan metadata JSONB (category/method/path/status_code/outcome/duration_ms/resource_ids opsional). Tidak menambah tabel/schema/migrasi atau menyalin body/query/credential. Catatan bisnis role/audit lama tetap. Detail cakupan HTTP, pencarian terfilter dan kegagalan penyimpanan dijelaskan di AUDIT_TRAIL.md.

Revision045_audit_retention menambah ix_role_audit_created_at(created_at,id). Retensi role_audit90hari di bawah persetujuanpengguna, cleanupstartup/tiapjam maks10ribu/putaran. Tabelledger/transaksi dan tabelauditlain tidak dibersihkan. Summarypenghapusan disimpan pada role_audit dalam transaksi yang sama; rollbackmigration hanyamelepasindeks dan tidakmengembalikandataexpired. Backup/review/hasilawal tercatat di DEVELOPMENT_LOG dan AUDIT_TRAIL.md.

Resetdata29November2026 ataspermintaanpengguna mempertahankan BEI209184/master945/IHSGYahoo241 danidentity/config/audit; 3125barisnonbaseline termasukberita/kalender/sinyal/portofolio/paper dikosongkan. Schema045 tetap, tanpa drop/truncatecascade/resetsequence. Backup danhashverifikasi tersedia di DB_BEI_BASELINE_RESET.md serta DB_BEI_BASELINE_RESET_2026-11-29.json. Angkasinyal2835 padacatatan041 diatas adalahriwayatsebelumreset, bukanjumlahaktifsekarang.
