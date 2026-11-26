## Perbaikan Data Saham ? 26 November 2026

Daftar lama memakai `market_close` sehingga hanya simbol yang memiliki histori provider dapat dipilih; pencarian default juga memakai preferensi sumber harga tersebut. Menu sekarang memprioritaskan BEI EOD dan daftar master BEI melalui endpoint terautentikasi `/api/v1/market/issuers`. Pencarian kode TLKM diuji terhadap database development menggunakan TestClient dan otorisasi mock: satu emiten serta satu baris BEI EOD bertanggal 2026-11-25 ditemukan. Sumber lain tetap dapat dipilih secara eksplisit; indikator tidak dihitung dari ringkasan EOD.

Server port 8000 yang sedang berjalan belum memuat endpoint master baru (404), sementara endpoint BEI EOD yang sudah ada tersedia. Frontend menyediakan fallback daftar kode dari BEI EOD tanggal terkini untuk server tersebut; pencarian fallback memakai kode saham lengkap. Master lengkap/metadata memerlukan server backend memuat ulang kode baru. Server tidak dihentikan karena terdapat beberapa listener pada port yang sama. Vite yang aktif telah menyajikan halaman yang diperbarui.

Regresi pada database test terpisah: 129 lulus, 3 warning deprecation. Test frontend: 6 lulus; build produksi berhasil. Pemeriksaan visual dan login manual belum dilakukan; tidak ada provider eksternal dipanggil.

# Tindak lanjut validasi ? 26 November 2026

**Pelaksanaan: 5/5 kelompok diperiksa dan ditangani, dengan blocker dicatat. Production readiness: NOT YET READY.** Data OHLCV seluruh universe, lisensi/izin provider, pengujian visual manual, dan uji systemd produksi belum terbukti. Laporan sebelumnya di bawah merupakan arsip, bukan status terkini.

| Kelompok | Hasil, akar masalah dan batasan | Bukti |
|---|---|---|
| Cakupan OHLCV | Master dan EOD diimpor dengan `--universe-only`, sedangkan harga provider memerlukan pilihan dan izin eksplisit. `market_close` hanya BBCA, bukan bukti kesalahan mapping atau 944 kegagalan provider; tabel status provider dan checkpoint kosong. EOD dipisahkan dari candle. | `docs/coverage_per_symbol_20261126.csv` (945 simbol), `docs/coverage_per_date_20261126.csv` (241 kombinasi jenis/tanggal/sumber). OHLCV 1/945, EOD 945/945 pada 2026-11-25. Tidak ada provider dipanggil. |
| Trailing posisi | Kalkulator sebelumnya stateless. State dan histori kini terpisah menurut jenis akun, pemilik, simbol dan siklus; state diperbarui atomik di bawah kunci akun dan direset ketika posisi nol dibuka kembali, tanpa menghapus histori. UI tersedia untuk paper dan portofolio. | `position_trailing.py`, route/repository kedua modul, `PositionTrailing.vue`, migration 032/033, `tests/test_position_trailing.py`. Tes mencakup perubahan ATR/peak, proses baru, simbol berbeda, pemilik lain, tutup/buka lagi lewat transaksi. Stop bersifat **advisory**, tidak mengeksekusi order dan tidak mengubah stop manual paper. |
| Fraksi BEI | Pembulatan sebelumnya desimal generik. Stop/target dibulatkan turun, aktivasi naik, dengan tick ditentukan close terakhir yang tersedia sebagai pendekatan previous. Stop lama dinaikkan ke tick berikutnya bila perlu agar tidak turun. | `tick.py`, `risk_management.py`, `tests/test_market_tick.py`. Sumber resmi: https://www.idx.co.id/id/produk/mekanisme-dan-jam-perdagangan/ . Data terakhir bisa stale dan tidak menjamin previous sesi aktual, aksi korporasi atau batas auto-rejection. |
| Error provider | Pesan provider tidak tepercaya bisa memuat secret. Output subprocess mentah tidak disimpan di report; hanya metadata aman seperti HTTP status/exit code, dan output library ditekan saat panggilan sinkron. | `app/core/redaction.py`, adapter API, `sync_market.py`, `run_provider_batch.py`, `tests/test_provider_redaction.py`. Redaksi jalur yang diperiksa tidak membuktikan keamanan semua library atau log di deployment. |
| Scheduler dan recovery | Health 22:00 bisa lebih awal dari akhir batch 6 jam; service lama memeriksa report usang. Health template berbagi host lock dan dapat menunda pemeriksaan bila advisory lock database menunjukkan batch aktif; runner memakai advisory lock lintas proses untuk database yang sama. | `newbiestocks-market-sync-health.service`, checker, runner, `test_market_sync_units.py`, `test_provider_batch_lock.py`, `docs/nightly-provider-batch.md`. Test template bersifat statis, bukan uji systemd produksi. Health yang ditunda tidak membuktikan data segar dan perlu dicek lagi setelah batch. Skrip sinkronisasi lain di luar runner tidak otomatis memakai lock ini. Tidak ada timer/service yang diaktifkan. |

## Dashboard BEI EOD

Dashboard menggunakan ringkasan BEI yang sudah ada, bukan batch provider. Halaman awal mengambil tanggal terkini dan 50 saham; halaman 50 berikutnya diambil ketika geser ke ujung atau tombol dipilih. Kartu menampilkan kode, harga, selisih dan grafik hijau/merah; datar netral. Grafik mini menunjukkan dua titik: close sebelumnya yang dihitung dari close dikurangi selisih BEI, dan close EOD. Pemeriksaan workbook 2026-11-25 menunjukkan hubungan tersebut cocok pada 945/945 baris. Ini bukan grafik intraday atau candle OHLCV. Jika data pembanding tidak tersedia, grafik tidak dibuat.

## Migrasi dan validasi

- Backup development `backups/pre_trailing_20261126_163259.dump` dan `backups/pre_trailing_provenance_20261126_164512.dump` diperiksa dengan `pg_restore --list` sebelum migration 032 dan 033. Database development saat ini `033_trailing_provenance` (head). Database test terpisah `codex_trailing_20261126_test` dipertahankan.
- Regresi lengkap pada database test terpisah: **127 passed, 3 warnings**. Sebelumnya lima test integrasi gagal karena path script atau kontrak test lama dan satu fixture rate limit memakai hash lama; test diperbarui tanpa menghapus perubahan pengguna. Warning adalah deprecation Starlette/AnyIO.
- Frontend `node --test tests/bei-eod.test.js`: **4 passed**. `npm.cmd run build`: berhasil, 1811 modul. Pemeriksaan visual browser masih terblokir: Chrome dan Edge headless gagal menjalankan GPU process pada lingkungan ini; responsive dan dark/light belum terbukti secara visual.
- Health dan ready backend port 8000 merespons 200; route trailing menolak request tanpa sesi dengan 401. Tidak ada kredensial pengguna dicatat dan tidak ada pengambilan provider atau aktivasi scheduler.
- File yang disentuh: backend market `risk_management.py`, `position_trailing.py`, `tick.py`, `trailing_schema.py`, adapter `api_co_id.py`, `app/core/redaction.py`, route/repository paper dan portofolio, migration 032/033, batch/checker/sync dan template health, tes serta dokumen. Frontend: dashboard, kartu saham, komponen trailing, services, token warna dan tes EOD. Perubahan pengguna yang sebelumnya ada pada `tests/test_market.py`, `tests/test_news.py`, dan `StockTicker.vue` dipertahankan dan dikembangkan seperlunya.

## Query cakupan yang dapat diulang

```sql
SELECT u.symbol, count(m.id) AS bars, min(m.market_date) AS tanggal_awal,
       max(m.market_date) AS tanggal_terakhir
FROM idx_issuer_universe u LEFT JOIN market_close m ON m.symbol=u.symbol
WHERE u.is_active GROUP BY u.symbol ORDER BY u.symbol;

SELECT market_date, source, count(*) AS rows, count(DISTINCT symbol) AS symbols
FROM market_close GROUP BY market_date, source ORDER BY market_date, source;
```

# Laporan validasi NewbieStocks — 26 November 2026

Checklist: **10/10 (100%)** diperiksa dan didokumentasikan, termasuk tugas dengan bagian BLOCKED; persentase ini adalah pelaksanaan checklist, bukan kesiapan produksi. Task 5, 8 dan 10 memiliki bagian BLOCKED karena persetujuan atau akses eksternal. **Production readiness: NOT YET READY.** Status BLOCKED tidak berarti fitur siap produksi.

| Task | Status | Bukti | Blocker/catatan |
|---|---|---|---|
| 1 | PASS | pytest 88 passed, 19 skipped; build Vite sukses pada final | 19 test dilewati |
| 2 | PASS dengan batasan | health/ready backend dan proxy 200 | Login/dashboard manual belum diverifikasi |
| 3 | PASS dengan catatan | 945 baris EOD, 945 master; hasil parser dibandingkan database | 111 high/low NULL; asal sel dibuktikan di bawah |
| 4 | PASS dengan batasan | Pemeriksaan skema, kualitas dan workbook di bawah | OHLCV untuk 944 simbol belum tersedia; endpoint terautentikasi belum diuji live |
| 5 | BLOCKED (live); mock PASS | 17 provider batch/report tests lulus | Persetujuan provider, tujuan, kuota, ketentuan dan lima simbol belum ada |
| 6 | PASS sebagai audit coverage | 945/945 EOD; 1/945 OHLCV | EOD satu tanggal bukan realtime atau histori lengkap |
| 7 | PASS audit dengan batasan | Audit kode, UI dan test batas signal, ATR, indikator, sizing dan point-in-time | Test integrasi database terpisah dilewati; tick, gap dan state trailing memiliki keterbatasan yang dicatat |
| 8 | BLOCKED sebagian | Importer hanya upsert EOD; upgrade 030/031 additive; empat tabel dibandingkan dengan backup pre-import | Implementasi recap khusus tidak ditemukan; identitas dan jadwal recap yang lain tidak dapat dibuktikan tanpa lokasi atau baseline |
| 9 | PASS sebagai audit template dengan risiko | Unit dan template ditinjau; 17 mock test | Status server produksi tak diketahui; report dapat menyimpan output yang belum disanitasi |
| 10 | BLOCKED sebagian | pytest, build, migration, health dan EOD TestClient dengan auth mock selesai | Login/dashboard, UI visual dan status proses/scheduler memerlukan akses lingkungan yang belum tersedia |

## Data dan bukti

Database aktif dibaca dengan transaksi `SET TRANSACTION READ ONLY`: `newbie_stocks`, revision `031_bei_eod_summary` sama dengan `alembic heads`. `market_close`: 240 bar, BBCA saja, sumber `api.co.id`, 2025-11-25 s.d. 2026-11-25, semua OHLCV terisi. Dari 945 master aktif, 1 memiliki data (0,106%), 944 tidak. Daftar gap dapat direproduksi tanpa menulis data:

```sql
SELECT u.symbol FROM idx_issuer_universe u
WHERE u.is_active AND NOT EXISTS
  (SELECT 1 FROM market_close m WHERE m.symbol=u.symbol)
ORDER BY u.symbol;
```

`bei_eod_summary`: 945 simbol, tanggal 2026-11-25 saja, sumber `bei.public.eod`, 945/945 aktif, tidak ada yang hilang pada tanggal tersebut; close dan volume tidak NULL. Sebanyak 111 high/low NULL (11,75%). Pemeriksaan workbook asli: seluruh 111 baris memiliki sel `Tertinggi`, `Terendah`, `Volume`, `Nilai`, `Frekuensi` masing-masing 0; parser mengubah high/low sentinel menjadi NULL. Perbandingan hasil parser terhadap database untuk high, low, close, volume: 0 mismatch dari 945. Tidak dibuat estimasi. Tidak ditemukan harga terisi nonpositif, pelanggaran high/low terhadap close (dan open untuk market_close), volume negatif atau duplikasi symbol/date/source pada kedua tabel. Kedua tabel memiliki unique constraint symbol/date/source dan indeks symbol/date; EOD juga indeks date/symbol. EOD tidak menyimpan open; workbook memiliki kolom Open Price tetapi kontrak importer tidak memetakan open. EOD bukan candle lengkap, intraday atau realtime.

Grafik, indikator, signal dan rencana ATR memakai `market_close`, bukan EOD. Ketiadaan histori membatasi indikator, stop loss, trailing, take profit, signal dan analisis berbasis histori; tidak dapat menyimpulkan semua saham punya harga terkini. Cakupan harga terbaru hanya dibuktikan sebagai tanggal maksimum data tersimpan; bukan jaminan freshness provider.

## Provider dan scheduler

`run_provider_batch.py` mewajibkan flag opt-in provider, melakukan retry linear, timeout per simbol, isolasi error, report JSON atomik dan exit nonzero saat gagal. `--max-symbols` default 0 berarti semua: batas lima dalam rencana ini harus ditegakkan operator. Per-symbol pagination checkpoint tersedia di `sync_market.py`; tidak ada checkpoint global posisi batch. Report menyimpan potongan stdout/stderr subprocess tanpa redaksi eksplisit: kebocoran secret melalui error provider belum dapat dikesampingkan; jangan gunakan live sebelum ditinjau. `MARKET_SYNC_EXPECTED_SYMBOL_COUNT` ada dalam contoh environment tetapi tidak diteruskan dalam ExecStart template.

Template systemd menggunakan akun `newbiestocks`, environment file eksternal, lock host, timeout 6 jam; timer 18:30 waktu host dan health 22:00, persistent dengan random delay 5 menit, host harus Asia/Jakarta. Timeout 900 detik dengan 2 retry berpotensi 45 menit per simbol, sehingga enam jam dapat habis dan health 22:00 dapat berjalan sebelum batch selesai; report akhir baru ditulis setelah seluruh batch selesai. Checker memeriksa usia, jumlah dan kegagalan, bukan kesegaran setiap candle. Template bukan bukti instalasi atau status produksi. Query proses lokal via CIM ditolak Access denied; tidak dapat memastikan tidak ada batch/scheduler aktif. Tidak ada timer atau job yang diaktifkan dalam validasi ini.

## Audit awal rumus dan recap

Signal menggunakan minimal 50 observasi dan batas usia 5 hari; BUY jika score >=70, close > SMA20, histogram MACD >0 dan RSI <=70; SELL jika score <=30, close < SMA20 dan histogram <=0; selainnya HOLD, sementara data yang tidak memenuhi syarat menghasilkan NO SIGNAL. Query point-in-time membatasi market_date, fetched_at dan source_timestamp; backtest memakai histori yang tersedia sebelum hari eksekusi dan test cutoff serta future-data tersedia. SMA 5/20/50/200, EMA 9/21/50, RSI14 dan MACD 12/26/9; warm-up mengembalikan null ketika belum cukup. ATR14 memerlukan 15 candle; stop = entry - max(2 ATR, 3% entry), target 1,5R/2R/3R, trailing aktif pada 1R dan max(stop, peak - 2 ATR). Pembulatan dua desimal bukan pembulatan tick BEI; gap, biaya dan slippage tidak dimodelkan dalam rencana ATR. Trailing bergantung peak yang diberikan, sehingga monotonicity bergantung pemeliharaan peak oleh pemanggil. Paper risk engine tersendiri memeriksa lot, kas, risiko, fee dan slippage. UI rencana ATR dan kalkulator risiko mengirim input serta menampilkan hasil backend; tidak ditemukan rumus ATR/ukuran posisi paralel pada UI yang ditinjau. Pemeriksaan statis ini bukan pengujian end-to-end.

Upgrade migration 030 membuat tabel preferensi baru, 031 membuat tabel EOD baru; importer EOD hanya menulis tabel EOD. Pencarian `recap|rekap` hanya menemukan keterangan dokumentasi, bukan implementasi bernama tersebut. Backup pre-import dibandingkan tanpa restore menggunakan `pg_restore --data-only --table <tabel> -f -` dan perbandingan SHA-256 baris COPY terurut dengan SELECT read-only: `market_close` 240/240, `market_indicator` 1/1, `market_signal` 0/0 dan `market_sync_checkpoint` 0/0 identik. Ini hanya membuktikan empat tabel tersebut; identitas dan jadwal recap lain serta regresi recap khusus tidak terbukti karena implementasinya belum teridentifikasi. Pipeline market intelligence memiliki target publikasi 20:45 WIB dan pengumpulan 17:00 default, tidak diubah.

## Final acceptance dan reproduksi

- `.\.venv\Scripts\python.exe -m pytest -q`: 88 passed, 19 skipped, 3 deprecation warnings. Sebagian test integrasi mensyaratkan environment/database test terpisah; jangan anggap tercakup.
- `.\.venv\Scripts\python.exe -m pytest -q tests/test_provider_batch.py tests/test_provider_batch_report.py`: 17 passed.
- `npm run build` terhalang execution policy PowerShell; `npm.cmd run build` sukses Vite 6.4.6, 1809 modules. Tidak ada script lint/type-check resmi di package.json.
- `python -m alembic current` dan `heads`: 031 head.
- GET port 8000 health/ready dan proxy localhost:5173: masing-masing 200. EOD tanpa session 401; limit=0 422. TestClient memakai data development dan mock otorisasi: EOD pagination 500+445, 945 simbol unik, tanggal/source dan schema benar; simbol tidak valid dan rentang tanggal terbalik 422. Coverage endpoint mengembalikan 945 master, satu simbol harga dan 944 kosong. Ini bukan autentikasi sungguhan atau endpoint daftar master lengkap. Login dan dashboard belum diuji live.
- Warna HOLD di Dashboard dan Market Intelligence diperbaiki menggunakan token netral; BUY hijau dan SELL merah diperiksa secara statis. Chrome headless gagal karena GPU process tidak dapat berjalan; dark/light dan responsive belum diuji visual. Tidak ada kredensial yang dibaca atau dicatat untuk login.

## Perubahan dan rekomendasi

Status awal backend: `tests/test_market.py`, `tests/test_news.py` modified; `backups/` untracked. Frontend: `src/components/market/StockTicker.vue` modified; branch tertinggal 16 commit. Semua perubahan sebelumnya dipertahankan. Laporan dan development log ditambahkan, `tests/test_validation_risk_edges.py` menambah 20 kasus pengujian edge; frontend `src/pages/Dashboard.vue` dan `src/pages/MarketIntelligence.vue` memakai warna HOLD netral. Tidak ada perubahan rumus, importer, data atau jadwal.

Sebelum deployment: jalankan pengujian integrasi pada database test terpisah dan buktikan integritas recap dari backup yang sah tanpa menimpa database, uji UI dan autentikasi dengan akun sah, sediakan OHLCV berizin dan validasi provider setelah persetujuan eksplisit. Tinjau sanitasi report dan batas timeout sebelum menjalankan batch. Tidak ada deployment otomatis.

## Lanjutan audit 26 November

Test baru mencakup batas RSI 70/71, BUY/SELL/HOLD, indikator null, trailing pada dan setelah aktivasi, data kurang, lot, likuiditas, fee dan kas nol. Test backtest yang sudah ada memeriksa informasi masa depan dan gap; query histori diurutkan kronologis dan keputusan memakai data sebelum hari eksekusi. Pengujian batas tambahan mencakup skor 70/30 dan sisi tepat di luarnya, SMA warm-up, RSI datar/naik, volume nol, gap ATR, dan setiap pembatas sizing. UI diperiksa statis, sementara pengujian integrasi test database dilewati; perilaku tick BEI dan state trailing belum diimplementasikan dan tidak dianggap terbukti. Sizing memakai minimum batas risiko, kas, alokasi dan likuiditas; fee/slippage dimodelkan, lot dapat dikonfigurasi. Pada trailing, puncak harus dikelola pemanggil; tidak ada state stop yang menjamin tidak melonggar jika ATR atau peak berubah.

Pemeriksaan Windows `schtasks /Query /TN NewbieStocks-Market-Intelligence` mengembalikan path not found; ini tidak membuktikan tidak ada scheduler dengan nama lain. CIM process query ditolak. Status produksi tetap tidak diketahui.

### Audit formula tambahan

- Signal: score 70 dengan syarat tren/momentum menghasilkan BUY; 69,99 HOLD; score 30 dengan tren negatif dan MACD <= 0 menghasilkan SELL; 30,01 HOLD; kesetaraan close/SMA tidak memenuhi syarat ketat. Data indikator wajib null menghasilkan NO SIGNAL. Skor adalah heuristik, bukan probabilitas.
- Indikator: riwayat newest-first dibalik sebelum SMA/EMA/RSI/MACD; SMA20 butuh 20, RSI14 butuh 15 close, MACD signal 12/26/9; 20 volume sebelumnya nol menghasilkan rasio NULL. Close pada market_close wajib positif dan tidak NULL; high/volume yang hilang membuat indikator terkait NULL.
- ATR: true range memakai maksimum high-low dan gap dari close sebelumnya; 14 true range butuh 15 candle, ATR nol/riwayat kurang menghasilkan tanpa rencana. Stop dan TP dibulatkan 0,01, bukan tick BEI. Trailing tidak menyimpan peak/stop sebelumnya dan tidak menjamin stop tidak melonggar bila input peak atau ATR berubah.
- Position sizing mengambil minimum lot dari budget risiko, kas, alokasi dan likuiditas; fee/slippage diperhitungkan. Lot ditentukan input, default UI 100 saham; setiap limit dan kas nol memiliki test. Paper risk memeriksa eksposur dan biaya; gap aktual tetap dapat melebihi risiko.
- Backtest SMA5/20, EMA9/21, RSI14 menggunakan histori tersedia sebelum tengah malam Asia/Jakarta; uji existing mencakup data terlambat serta gap. Ini tidak membuktikan data lisensi, fill realistis, coverage kalender bursa atau seluruh skenario pasar.

## Pembaruan dashboard dan Data Saham

Dashboard dapat mencari kode saham lengkap pada tanggal BEI EOD aktif tanpa memuat seluruh universe; daftar horizontal tetap dimuat bertahap. Menu Data Saham sekarang menampilkan tabel EOD berpaginasi dengan pencarian kode. Open belum disimpan pada tabel EOD dan ditampilkan sebagai tidak tersedia; perubahan tidak mengimpor ulang workbook atau mengisi estimasi. Menu Keamanan Akun tetap tersedia dari profil, tautan sidebar duplikat dihapus. Validasi frontend: 7 test lulus dan build berhasil; tampilan belum diverifikasi secara visual.
