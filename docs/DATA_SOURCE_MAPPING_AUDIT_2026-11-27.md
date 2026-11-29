# Audit sumber data NewbieStocks — 27 November 2026

## Lingkup dan status

**Pembaruan setelah audit:** atas permintaan penggunaan pribadi, 240 bar indeks `^JKSE` dari Yahoo untuk 2025-11-26 s.d. 2026-11-26 diimpor ke `market_close`. Dashboard membaca penutupan historis ini; indeks dikecualikan dari daftar saham dan snapshot screener. Tidak ada pengambilan terjadwal, dan waktu tengah malam yang disimpan hanyalah penanda tanggal, bukan waktu publikasi. Data tidak boleh dianggap realtime; ketentuan penyedia tetap perlu diperhatikan.

Audit ini memetakan rute aktual, layanan frontend, router backend, adapter dan pekerjaan ingestion, serta metadata database lokal secara read-only. Ini bukan pernyataan bahwa integrasi siap produksi. Basis kode frontend `main` berisi perubahan lokal; backend `main` juga memiliki perubahan dan file baru sebelum audit. Perubahan tersebut tidak dihapus. Dokumen target berada di `Downloads/NewbieStocks_DATA_SOURCE_MAPPING_FOR_CODEX.md`.

Database development yang dibaca: revision `034_bei_eod_open_price`; 945 emiten aktif; BEI EOD 18.063 baris, 963 simbol sepanjang 19 tanggal (2026-11-02 s.d. 2026-11-26); `market_close` 240 bar dari api.co.id untuk BBCA; `market_indicator` 1 simbol; `stock_fundamental`, `news_article`, `calendar_event`, `model_registry`, dan `issuer_classification` masing-masing 0 baris. Hitungan dapat berubah dan tidak menunjukkan kelengkapan setiap tanggal. Nilai finansial, identitas pengguna, dan secret tidak dicatat.

## Inventaris dan matriks aktual

Semua endpoint berikut relatif terhadap `/api/v1`. Target Yahoo adalah **kandidat yang belum disetujui untuk feed multi-user**; BI/BPS adalah target, belum ditemukan adapter produksi. `market_close` dan `bei_eod_summary` adalah tabel terpisah. Tanda *perlu verifikasi* berarti implementasi ditemukan tetapi integrasi atau freshness aktual belum diuji dalam browser.

| Halaman / lokasi aktual | Data dan endpoint internal saat ini | Penyimpanan / sumber saat ini | Target dan celah utama |
|---|---|---|---|
| Login `/login` | `/auth/login`, `/auth/register`, `/auth/me` | `mst_user`, `trx_user_session` | Identitas lokal; pengujian keamanan dan sesi menyeluruh belum dilakukan. |
| Dashboard `/` | `/market/bei-eod`, `/favorites`, `/market-intelligence/*`, `/stocks/^JKSE/prices` | `bei_eod_summary`, `trx_user_favorite`, `market_signal`, `market_close` | IHSG belum tersimpan; `^JKSE` kandidat Yahoo atau indeks resmi BEI; metadata freshness dan hak penggunaan perlu diverifikasi. |
| Data Saham `/stocks` | `/market/bei-eod`, `/market/issuers`, `/stocks/{symbol}/prices`, `/stocks/{symbol}/indicators`, `/favorites` | `bei_eod_summary`, `idx_issuer_universe`, `market_close`, `trx_user_favorite` | BEI EOD historis bukan feed intraday/OHLC lengkap. Histori terverifikasi dan identitas/sesi masih terbatas. |
| Fundamental `/fundamental` | `/stocks/{symbol}/fundamentals`, `/summary`, `/score`, `/market/sources` | `stock_fundamental`; kosong | Target laporan IDX/emiten dengan periode, unit, publikasi dan restatement; mapping XBRL perlu review. |
| Screener `/screener` | `/screener/run`, `/market/sources` | `market_indicator`, `market_close` | Hanya BBCA snapshot; target OHLCV valid satu sumber, serta fundamental screener belum tersedia. |
| Portofolio `/portfolios` | `/portfolios/*`, `/market/bei-eod` | ledger `portfolio*`; `market_close` untuk analitik; BEI sebagai referensi | Milik user dari sesi; harga BEI pada tampilan bukan valuasi otomatis. Harga, staleness dan cakupan histori untuk analitik perlu validasi. |
| Kalkulator Risiko `/risk` | `/risk/position-size` | Perhitungan deterministik atas input manual | Tidak mengambil quote; belum menyertakan semua gap, exposure dan corporate actions. |
| Paper Trading `/paper` | `/paper/accounts/*`, `/market/bei-eod` | `paper_account`, `paper_position`, `paper_order`; BEI sebagai referensi | Simulasi dan input harga manual; bukan broker. Quote otomatis belum terintegrasi dengan Risk Engine. |
| Backtest `/backtests` | `/backtests/*` | `backtest_run`, `market_close` | Data point-in-time dan cakupan OHLCV sangat terbatas; fee/slippage didukung, corporate action dan survivorship masih terbatas. |
| Market Intelligence `/intelligence` | `/market-intelligence/signals`, `/coverage`, `/market-regime`, `/stocks/{symbol}/trading-plan`, `/market/provider-quota` | `market_signal`, `market_close`, `bei_eod_summary`, `issuer_classification`, meter lokal | 945 NO SIGNAL terakhir; **konflik kebijakan BEI** pada signal engine perlu diselesaikan sebelum sinyal BEI dipercaya. Breadth BEI close/change bukan IHSG atau label regime. |
| Berita `/news` | `/news` | `news_article`; kosong; collector GDELT/RSS tersedia | Lisensi, pemetaan emiten, deduplikasi, observability dan cakupan perlu ditinjau; sentimen judul heuristik. |
| Kalender Ekonomi `/calendar` | `/calendar` | `calendar_event`; kosong; impor manual | Target BI/BPS dan sumber resmi yang diizinkan, beserta tanggal observasi/publikasi; bukan kalender perdagangan otomatis. |
| Sumber Data `/source-settings` | `/settings`, `/market/sources` | `user_source_preference`, `user_market_provider_preference` dan sumber tersimpan | Preferensi per user; perlu governance sumber, hak, secret backend dan status kualitas. |
| Perbandingan Sumber `/source-comparison` | `/stocks/{symbol}/prices/compare`, `/market/sources` | `market_close` | Perlu dua sumber valid dan tanggal yang sejajar; BEI EOD terpisah dan belum menjadi seri perbandingan ini. |
| Pengguna dan Role `/users` | `/users`, `/roles`, `/permissions`, `/issuer-classifications` | `mst_user`, `mst_role`, `mst_permission`, `cfg_*`, `issuer_classification` | Backend memeriksa izin; pengujian isolasi dan administrasi tetap diperlukan. Klasifikasi saat ini kosong. |
| Audit Akses `/audit` | `/system/audit` | audit role/sistem | Data administrasi lokal; cakupan dan retensi audit perlu diperiksa. |
| Registry Model `/models` | `/models`, `/models/{id}/preview` | `model_registry`; kosong | Riset saja; kalibrasi dan evaluasi out-of-sample diperlukan sebelum confidence. |
| Keamanan Akun `/account` (menu profil) | `/auth/profile`, `/auth/sessions`, `/auth/password/change` | `mst_user`, `trx_user_session` | Sesi milik user; pengujian dan security review diperlukan. |
| Notifikasi (header) | `/notifications`, `/notification-settings`, WebSocket notifikasi | `notification`, `notification_setting` | Kanal in-app; Telegram/WhatsApp belum diimplementasikan. |
| 404 fallback | Tidak ada provider | Tidak ada | Halaman navigasi; bukan menu data. |

Bidang yang tidak punya sumber implementasi tervalidasi — foreign flow, indeks sektor resmi, harga intraday terverifikasi, daftar corporate action lengkap, BI/BPS otomatis, quote latency dan sesi perdagangan resmi — tetap **tidak tersedia**, tidak diisi dengan nilai turunan yang menyerupai data resmi. Tidak ada pemanggilan provider eksternal langsung dari service frontend yang diperiksa; frontend memakai API internal.

## Provider dan kualitas

`app/modules/market/providers/yahoo_finance.py` menggunakan `yfinance`, data daily `auto_adjust=False`, timeout 20 detik. `scripts/market/sync_market.py` dan job universe mensyaratkan `--allow-unofficial-yahoo`; default bukan Yahoo. Api.co.id memiliki adapter, batas halaman, meter kuota lokal dan checkpoint; EOD resmi memiliki importer operator yang terpisah. Scheduler nightly tersedia, tetapi kepatuhan kalender perdagangan resmi, pencegahan overlap menyeluruh, latency, dan pemulihan semua provider belum terbukti.

Sampel POC tersedia di `docs/YAHOO_PROVIDER_POC_2026-11-27.json`: satu pengambilan daily dan 5 menit untuk `^JKSE`, `BBCA.JK`, `BBRI.JK`, pada 17:24 WIB setelah sesi yang diuji. Daily masing-masing 5 bar dan indeks tanggal naive; intraday 315/323/323 bar dengan indeks `Asia/Jakarta`. Contoh timestamp 5m terakhir 16:00 WIB untuk `^JKSE` dan 16:10 WIB untuk kedua saham; ini **bukan ukuran delay** dan tidak membuktikan timestamp publikasi, keterlambatan feed atau ketersediaan intraday saat sesi aktif. Nilai mentah sampel bersifat output provider, tidak diimpor. Tidak ada pengulangan window sesi aktif, pengukuran latency, rekonsiliasi BEI, atau pembuktian kelengkapan interval.

Yahoo menamai `^JKSE` IDX COMPOSITE di [halaman provider](https://finance.yahoo.com/quote/%5EJKSE/); ini belum membuktikan kesesuaian lisensi atau kualitas integrasi. Dokumentasi [yfinance](https://ranaroussi.github.io/yfinance/index.html) menyatakan pustaka tidak resmi dan penggunaan API dimaksudkan personal. [Yahoo Terms of Service](https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html) memuat pembatasan pengumpulan otomatis tanpa izin terlebih dahulu; keberlakuan terms dan hak akses perlu dikonfirmasi kepada pemilik data. POC sudah dilakukan sekali sebelum pembatasan ini selesai ditinjau; tidak dilakukan pengulangan otomatis atau ingestion. Akses teknis tidak membuktikan izin untuk redistribusi aplikasi multi-user. Gunakan sumber resmi atau berlisensi yang disetujui sebelum penerapan tersebut.

## Temuan prioritas dan perubahan aman

1. **P0 — kebijakan BEI:** `evaluate_symbol` saat ini dapat membaca BEI EOD untuk indikator, bertentangan dengan `docs/bei-eod-summary.md` yang melarang indikator teknikal OHLC dari ringkasan ini. Ini perubahan lokal yang sudah ada. Jangan terbitkan ulang atau andalkan sinyal BEI sampai pemilik menetapkan kebijakan dan data tervalidasi. Tidak menghapus sinyal/data yang telah ada.
2. **P0 — Yahoo belum layak feed multi-user:** tidak ada bukti izin otomatisasi atau redistribusi. Jangan mengaktifkan default, scheduler, atau pemasangan publik berdasarkan POC ini.
3. **P1 — indeks:** adapter sebelumnya menambah `.JK` pada `^JKSE`; audit memperbaiki pemetaan adapter agar simbol `^JKSE` tetap apa adanya. CLI sinkronisasi masih memvalidasi sebagai simbol saham dan menolak `^JKSE`; tidak ada ingestion indeks atau perubahan schema/kontrak API. Desain identitas indeks terpisah, feed berizin, status dan timestamp nyata masih diperlukan.
4. **P1 — waktu:** jalur sync daily saat metadata provider tidak ada menggunakan awal tanggal WIB sebagai `source_timestamp`, bukan waktu publikasi terverifikasi. Nilai ini tidak boleh disalahartikan sebagai waktu sumber aktual; perlu desain metadata kompatibel sebelum perubahan schema/API.
5. **P1 — kualitas:** daily sample terakhir hari yang sama dapat belum final, data penyesuaian corporate action, sesi/holiday dan overlap jobs belum tervalidasi. Tidak menyatakan realtime, delayed terukur, atau EOD final.
6. **P2 — cakupan:** fundamental, berita, kalender, model dan klasifikasi kosong; BI/BPS, corporate action, foreign flow, intraday dan sumber indeks masih belum terhubung. Pertahankan empty/error state.

## Verifikasi dan pekerjaan tersisa

- POC Yahoo: enam permintaan sampel read-only, tidak menyimpan ke PostgreSQL; tidak mengukur lag sesi aktif atau mengesahkan izin. Sampel dipertahankan untuk audit.
- Unit simbol terisolasi: `.venv\\Scripts\\python.exe -m pytest tests/test_yahoo_symbol_mapping.py -q -p no:cacheprovider` — 3 lulus; mock, tidak memanggil provider maupun database.
- Frontend `npm.cmd run build` berhasil (1.820 modul). Build bukan browser QA; frontend `git diff --check` berhasil dengan peringatan line ending pada file lain.
- Test suite backend penuh belum dijalankan: database test dinonaktifkan dan tidak boleh diarahkan ke database aplikasi. Siapkan database test terisolasi dan setujui fase pengujian sebelum menjalankan suite. Browser QA, mobile, dark/light, failure/recovery provider, dan load tidak dijalankan.
- Belum ada migrasi, perubahan skema, ingest data ke PostgreSQL, pengaktifan provider baru, restart server, atau perubahan kontrak API. Tidak ada commit/push/merge. Adapter index change bukan jalur ingestion end-to-end.
- Frontend dan backend memiliki perubahan lokal pra-audit dan file backup; lihat `git status --short --branch` pada masing-masing repo. README backend berisi catatan revision 019 yang usang; pemeriksaan read-only aktual menunjukkan 034.
- **Belum siap merge/produksi:** diperlukan keputusan sumber yang berizin, desain indeks/schema dan timestamp yang disetujui, penanganan konflik BEI, pengamatan selama sesi, scheduler, integration tests terisolasi, dan browser QA.
