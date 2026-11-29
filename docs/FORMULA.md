# Formula SQL tersimpan

Atas permintaan pengguna, nama penyimpanan adalah `formula`, bukan query catalog.
Migration038 memperkenalkan tabel; migration039_shared_formulas memperluas
definisi query pasar bersama. Tabel ini tidak menghapus atau menggabungkan
histori, sinyal, atau ledger. SQL runtime dibaca dari database, sedangkan
kontrak nama, parameter, kolom dan batas hasil ada di app/db/formula_contracts.py.

## Isi tabel

Setiap baris formula berisi `sql_text`, scope shared_market,
enabled, version, updated_at, updated_by dan history JSONB. History menyimpan
versi konfigurasi SQL, bukan salinan hasil 945 saham. Trigger setiap UPDATE
menyimpan versi sebelumnya dan mencatat actor database/session_user serta waktu.
Nama/scope tidak dapat diubah; DELETE ditolak agar audit tidak hilang. Matikan
dengan enabled=false bila perlu. Downgrade menolak formula yang sudah diubah
atau ditambah sampai diekspor/direview.

Untuk melihat SQL yang benar-benar dipakai:

```sql
SELECT name, version, sql_text, enabled, updated_at, updated_by
FROM formula
WHERE name = 'market.signals';
```

Edit kolom sql_text melalui editor database yang berwenang. Tidak ada endpoint
yang menerima SQL/nama formula bebas dari frontend. Perubahan dibaca oleh
request backend berikutnya tanpa restart; tekan Perbarui di Market Intelligence
untuk membatalkan cache halaman/API frontend setelah perubahan manual DB.
SQL asli migration038 hanya seed instalasi, bukan fallback runtime.

## Cakupan migration039

| Nama tetap | Pemakaian | Batas baris per eksekusi |
| --- | --- | --- |
| market.signals | Daftar dan total sinyal Market Intelligence | 201 |
| bei.dates | Daftar tanggal impor BEI | 500 |
| bei.history.summary | Data Saham dan histori ringkasan BEI | 500 |
| bei.history.analysis | Histori untuk indikator BEI | 500 |
| bei.screener | Screener BEI, termasuk penanda halaman berikutnya | 51 |
| market.universe | Jumlah emiten aktif, tepat satu baris | 1 |
| market.coverage.totals | Agregat coverage, tepat satu baris | 1 |
| market.coverage.sources | Coverage per sumber | 10000 |
| market.breadth.bei | Data pembentuk breadth BEI | 10000 |
| market.breadth.legacy | Jalur sumber lama yang masih kompatibel | 10000 |

bei_queries.py memilih proyeksi summary/analysis dari allowlist lalu meneruskan
parameter simbol, sumber, tanggal dan available_by. Cutoff ketersediaan data
tetap berada dalam SQL; jangan menghapus guard tersebut ketika mengedit formula.
bei_screener_repository.py dan intelligence.py memakai nama tetap di atas.
Perhitungan indikator Python, otorisasi, ledger dan Risk Engine tetap berada
pada lapisannya; tidak semua perhitungan dipindahkan menjadi SQL.

## Kontrak dan eksekusi

`app/db/formula.py` adalah executor bersama. `intelligence.list_signals` dan
`count_signals` memanggil nama market.signals yang ditetapkan backend. Endpoint
tetap memeriksa autentikasi/market.view sebelum membaca formula.

- Formula merupakan satu SELECT/WITH. Set parameter harus tepat sesuai nama
  di formula_contracts.py. Untuk market.signals: `:signal_date`, `:source`,
  `:latest`, `:signal`, `:symbol`. Nilai di-bind,
  tidak disisipkan sebagai fragmen SQL oleh HTTP request.
- Kolom hasil mengikuti kontrak respons sinyal yang sudah dipakai frontend;
  executor memeriksa nama kolom sebelum mengembalikan halaman.
- Scope saat ini hanya data pasar bersama. Formula ini tidak mengeksekusi query
  ledger/personal; query user/tenant tetap pada repository dengan authorization
  yang ada. Pemindahan query personal memerlukan kontrak isolasi tersendiri.
- Transaksi PostgreSQL READ ONLY ditetapkan sebelum SELECT pertama, timeout8s.
  PostgreSQL menolak DML termasuk yang disembunyikan di CTE/function. Validasi
  awal bukan parser SQL lengkap dan bukan pengganti kontrol database.
- Daftar menambahkan LIMIT/OFFSET terikat sesuai batas tiap kontrak di atas.
  market.signals maksimum201 (200 data + penanda next).
  Total memakai `SELECT count(*) FROM (<formula sama>) AS formula_rows`.
  Filter/ranking/ORDER BY berada di SQL database, bukan digandakan dalam kode.
- Formula hilang, disabled, salah kontrak, syntax/error DB menghasilkan503
  tanpa membocorkan SQL atau pesan database. Tidak diam-diam memakai formula lama.
- Actor audit adalah akun DB; untuk audit per pengguna aplikasi diperlukan
  endpoint administrasi terpisah, yang belum dibuat.

## Pengujian

Jalankan [SQL probe](sql/test_market_signals_formula.sql) langsung di pgAdmin/psql.
Hasil total muncul di Messages sebagai NOTICE. Ubah filter_signal bila perlu.
Probe menggunakan transaksi READ ONLY dan ROLLBACK; tidak mengubah formula/data.

Alternatif CLI dari root backend, untuk formula tersimpan yang sama:

```powershell
.\.venv\Scripts\python.exe -m scripts.database.test_formula --signal BUY --limit 10 --offset 0
```

CLI mengembalikan total dan contoh data, tanpa menyimpan hasil atau memanggil provider.
Untuk menguji draft SQL sebelum UPDATE, jalankan draft di transaksi READ ONLY
dengan parameter yang sama dan batas waktu, lalu ROLLBACK. Setelah review dan
commit perubahan formula, ulangi SQL probe/CLI dan Perbarui frontend.

Verifikasi lokal read-only setelah migration038: total945, BUY158, HOLD562,
SELL121, NO SIGNAL104; halaman terakhir offset940 berisi5 baris. Pengujian
trigger UPDATE/audit dan penolakan DML secara integrasi belum dijalankan karena
DB test terisolasi dinonaktifkan; jangan memakai DB aplikasi untuk test mutasi.


## Catatan kelanjutan 2026-11-29

Artefak FORMULA_GLOBAL_VALIDATION_2026-11-29.json mencatat revision039,
sepuluh nama formula dan perbandingan read-only untuk summary, analysis,
cutoff, dates, coverage, breadth BEI/legacy serta screener/filter. Artefak
tersebut adalah catatan validasi pekerjaan sebelumnya, bukan hasil pengujian
ulang pada sesi kelanjutan ini. Status database aktual belum diperiksa ulang.

Migration039 hanya menambah sembilan definisi; market.signals berasal dari038.
Downgrade039 mengunci tabel dengan lock timeout5s dan menolak formula seed yang
version-nya sudah berubah. Ekspor/review konfigurasi sebelum downgrade. Cleanup XBRL040 kemudian diterapkan atas instruksi penghapusan pengguna,
setelah backup dan audit ulang. Migration berada di migrations/versions;
lihat DB_SIMPLIFICATION_PLAN_2026-11-29.md untuk bukti dan rollback.

Untuk menambah query pasar bersama: daftarkan nama/kontrak tetap, buat seed
Alembic, hubungkan consumer ke executor, lalu tambahkan pengujian kontrak dan
kompatibilitas. Pengujian dijalankan setelah izin pengguna. Jangan menyalin SQL
runtime ke consumer atau menerima SQL/nama formula bebas dari frontend.


## Schema aktif setelah041

Formula tetap satu tabel tersendiri, berisi10 definisi query pasar bersama;
hasil query tidak disimpan di formula. market.signals dan market.coverage.totals
versi2 membaca market_signal tunggal. is_current=true menandai hasil BEI terbaru,
false adalah arsip. latest=true memfilter current; filter tanggal tetap membaca
versi arsip/current seperti sebelumnya. Migration mengubah SQL dengan UPDATE
biasa sehingga formula_audit menyimpan versi1. Kontrak parameter/kolom tetap.

SQL pada038/039 adalah seed historis;041 mentransformasikannya untuk schema
baru. Jangan menyalin ulang SQL seed lama ke formula pada schema041 karena
market_signal_current sudah tidak ada. Downgrade041 menolak SQL yang telah
dikustomisasi sampai direview; pengembalian SQL juga melalui trigger audit.


Pembaruan validasi setelah izin pengguna29November2026: integrasi schema041 pada database disposable lulus untuk pembacaan current/arsip/count/coverage, audit SQL version/history, penolakan DML read-only dan penolakan downgrade SQL custom. Ini menggantikan status tertunda untuk cakupan tersebut; DB aplikasi tidak dipakai untuk test mutasi. Prosedur runner tersedia di README.


## Pembacaan berita042

Migration042 menambah dua formula tanpa tabel baru (total12definisi):
news.articles (limit100) dan news.market-context (limit5000). Parameter regex
include_pattern/promotion_pattern/retail_pattern di-bind dari kebijakan server;
context juga menerima start_at/cutoff. SQL menolak promo retail dan menerapkan
filter relevansi sebelum pagination. Response columns sama dengan pembacaan
berita sebelumnya. news.market-context tetap memeriksa source_seen_at dan
fetched_at <= cutoff. Downgrade menolak seed yang sudah dikustomisasi agar audit
konfigurasi tidak hilang diam-diam. Policy keyword di config/news_relevance.json
juga dipakai oleh ingestion; SQL bukan salinan filter hardcode di repository.


Migration043 menambah calendar.events (total13definisi) dengan start/end bound dan limit100. Query menerima timestampjadwal atau scheduled_date(date-only), tanpa menganggap midnight sebagai jamresmi. Kolom time_precision/importance_basis menjelaskan presisidan asal klasifikasi; scheduled_at dapatnull untukdate-only. Rincian kontrak di CALENDAR_AUTOMATIC.md.
