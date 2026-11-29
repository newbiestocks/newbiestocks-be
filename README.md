# newbiestocks

Aplikasi pengembangan analisis saham Indonesia dengan login, RBAC, data historis impor, screener, portofolio manual, paper trading, backtest terbatas dan notifikasi. Fitur-fitur ini masih memiliki batasan yang dijelaskan di bawah dan belum siap produksi.

Query sinyal Market Intelligence kini memakai SQL bernama `market.signals` pada
tabel `formula` (migration038), dapat direview/diubah langsung oleh administrator
database. Panduan parameter, versi, audit dan pengujian SQL read-only ada di
[docs/FORMULA.md](docs/FORMULA.md). Sepuluh query pasar bersama sudah memakai formula; lihat [struktur database terkini](docs/DATABASE_STRUCTURE.md).

## Persiapan Windows

1. Pasang Python 3.10+, Node.js, dan PostgreSQL. Database aplikasi lokal bernama `newbie_stocks` dan saat ini menggunakan role PostgreSQL `newbiestock_dev`; akun tersebut bukan nama database. Pada instalasi baru, siapkan database dan akun dengan hak minimum. Aplikasi tidak membuat atau menghapus database secara otomatis.
2. Salin `.env.example` menjadi `.env` di folder backend, atau jalankan `.\.venv\Scripts\python.exe -m scripts.dev.setup_env` setelah membuat virtual environment untuk mengisi development dan test secara interaktif. Database test dinonaktifkan atas pilihan pengguna; jangan mengarahkan test ke database aplikasi.
3. Di PowerShell dari folder `newbiestocks-be`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd ..\newbiestocks-fe
npm.cmd install
```

4. Jalankan backend pada terminal pertama:

```powershell
cd D:\Diki\Project\IDXStock\newbiestocks-be
.\.venv\Scripts\python.exe main.py
```

5. Jalankan frontend pada terminal kedua:

```powershell
cd D:\Diki\Project\IDXStock\newbiestocks-fe
npm.cmd run dev
```

Backend juga dapat dijalankan dengan `python main.py`; jika Python sistem digunakan dan `.venv` tersedia, skrip memakai Python dari `.venv` secara otomatis. Pastikan dependensi sudah dipasang ke `.venv` seperti langkah di atas. Server development mendengarkan di `127.0.0.1:8000` dengan reload otomatis; hentikan dengan Ctrl+C. Pastikan port 8000 tidak digunakan layanan lain. Buka alamat yang ditampilkan Vite (biasanya http://localhost:5173). Dokumentasi API tersedia di http://127.0.0.1:8000/docs. `/api/v1/health` memeriksa proses dan `/api/v1/ready` memeriksa koneksi database. Status 503 menunjukkan database belum siap; periksa konfigurasi dan server tanpa membagikan password.

## Environment dan migrasi

Semua pengaturan berada dalam `newbiestocks-be/.env`. Ubah `APP_ENV` menjadi `development`, `test`, atau `production` untuk memilih kelompok `DEVELOPMENT_`, `TEST_`, atau `PRODUCTION_`. Restart backend setelah perubahan. Variabel proses berawalan sama dapat menimpa nilai file; `$env:APP_ENV = 'test'` memilih test hanya untuk terminal tersebut. Production memerlukan origin HTTPS, cookie secure, dan secret tersendiri. File `.env` berisi password dan tidak boleh dibagikan atau di-commit. Database dan akun tidak dibuat otomatis. Konfigurasi lama tersimpan dalam `.legacy-config` sebagai cadangan dan tidak lagi dibaca. Database test dinonaktifkan; jangan gunakan database aplikasi untuk menjalankan test.

Dari folder `newbiestocks-be`, jalankan `.\.venv\Scripts\python.exe -m alembic upgrade head` setelah konfigurasi database siap. Migrasi identitas dan sesi sudah tersedia; migrasi baru ditambahkan sesuai fitur. Migrasi terakhir yang tercatat diterapkan pada database lokal adalah `019_user_settings`; migrasi `020_portfolio_reversal` dan `021_market_screener` tersedia di repository tetapi belum diterapkan ke `newbie_stocks`. Migrasi 021 bergantung pada 020. Periksa status dengan `alembic current` sebelum memutuskan migrasi. Jangan menjalankan `alembic upgrade head` sebelum backup dan persetujuan karena perubahan skema dilakukan pada database aktif. Tidak ada perubahan data otomatis saat startup.

Pengguna mengaktifkan kembali pengujian pada 29 November 2026. Jangan mengarahkan test ke database aplikasi; gunakan database terisolasi berakhiran `_test`. Pengujian integrasi sinyal dapat memakai runner sementara di bawah tanpa mengubah konfigurasi `.env`. Build frontend dapat dijalankan terpisah dari folder `newbiestocks-fe` dengan `npm.cmd run build`. Dokumentasi desain tersedia di folder `../idx-stock-analyzer-codex/`; catatan proyek terbaru ada di `docs/`.

Aplikasi ini bersifat informasi dan pembelajaran, tanpa eksekusi transaksi uang sungguhan pada tahap awal.


## Akun dan login lokal

Setelah menjalankan migrasi, buat akun melalui terminal dari folder `newbiestocks-be`:

```powershell
.\.venv\Scripts\python.exe -m scripts.admin.create_user
```

Masukkan email dan password minimal 8 karakter secara interaktif. Password tidak ditampilkan dan disimpan sebagai hash PBKDF2; pendaftaran juga tersedia dari halaman login. Buka halaman frontend untuk masuk. Logout meminta konfirmasi SweetAlert2. Sesi menggunakan cookie HttpOnly, berakhir setelah 12 jam, dan dihapus di server saat logout. Percobaan login yang gagal, permintaan pendaftaran, dan kegagalan verifikasi sandi saat mengganti sandi dibatasi berdasarkan alamat klien; kegagalan login dan pendaftaran duplikat juga dibatasi berdasarkan identitas email yang dinormalisasi selama jendela 15 menit. Kunci rate limit disimpan sebagai HMAC berbasis `APP_SECRET_KEY`, bukan hash tanpa kunci atau nilai mentah. Alamat klien berasal dari koneksi langsung; header `X-Forwarded-For` sengaja tidak dipercaya otomatis. Jika aplikasi ditempatkan di belakang reverse proxy, konfigurasi proxy tepercaya harus dirancang dan diverifikasi sebelum meneruskan alamat klien. Jangan menggunakan implementasi fondasi ini untuk produksi sebelum security review, RBAC, audit, manajemen sesi, dan perlindungan abuse lanjutan selesai.


## Struktur aplikasi

Backend `app/` berisi kode runtime API: `core/` untuk konfigurasi/keamanan, `db/` untuk koneksi, dan `modules/` untuk fitur bisnis. Seluruh CLI dan proses operasional berada di `scripts/`, dikelompokkan menurut fungsi: `admin/`, `dev/`, `database/`, `importers/`, `market/`, `news/`, `research/`, dan `xbrl/`. Jalankan script sebagai modul dari root backend, misalnya `python -m scripts.market.sync_market BBCA`, agar import package konsisten. `migrations/` khusus Alembic, `tests/` khusus pengujian, `config/` berisi registry/policy, dan `docs/` berisi dokumentasi. File `main.py` di root hanya launcher development yang meneruskan ke `app.main:app`.


## Role dan daftar pantauan

Migrasi `002_rbac` membuat role `User`, `Analyst`, `Admin`, dan `Super Admin` serta permission granular; seluruh akun yang sudah ada mendapat role `User`. Akun baru juga mendapat role `User` secara atomik. Penugasan role dan permission tersedia untuk Super Admin; tidak ada akun yang otomatis menjadi admin. Endpoint `GET /api/v1/auth/profile` memerlukan sesi serta permission `account.view`.

Migrasi `003_favorites` menambahkan daftar pantauan per pengguna dan permission `favorite.manage`. `GET /api/v1/favorites` mendukung `limit` (1–100) dan `offset`; `POST /api/v1/favorites` menambahkan `{ "symbol": "BBCA" }`, dan `DELETE /api/v1/favorites/{symbol}` menghapus kode milik sesi aktif. Operasi perubahan memerlukan origin yang diizinkan. Kode belum diverifikasi terhadap master emiten, dan belum menampilkan harga atau rekomendasi. Endpoint tidak menerima user ID dari client.

## Data pasar historis lokal

### IHSG Yahoo untuk riset personal

Dashboard dapat menampilkan penutupan historis `^JKSE` dari penyimpanan lokal. Pengambilan Yahoo bersifat opsional untuk riset personal dan tidak membuktikan hak redistribusi; periksa ketentuan penyedia. Perintah contoh di bawah melakukan penulisan ke database dan dapat memperbarui bar Yahoo dengan tanggal yang sama; tinjau rentang sebelum menjalankan:

```powershell
.\.venv\Scripts\python.exe -m scripts.market.sync_market '^JKSE' --source yahoo.finance --allow-unofficial-yahoo --from 2025-11-26 --to 2026-11-26
```

Jalankan perintah dari folder backend. Data ditandai historis, tidak ada scheduler otomatis, dan snapshot screener saham tidak dibuat untuk indeks. Yahoo tidak menyediakan waktu publikasi dalam jalur impor ini; timestamp tengah malam yang tersimpan adalah penanda tanggal teknis, bukan waktu publikasi. Dashboard menampilkan waktu impor dan menyatakan waktu publikasi tidak tersedia. Data tanggal yang masih berjalan tidak otomatis dianggap sebagai penutupan final.

Data historis dapat diimpor menggunakan CSV dari sumber yang pengguna memiliki hak untuk gunakan. Formatnya:

```csv
symbol,market_date,open_price,high_price,low_price,close_price,volume,source,source_timestamp
BBCA,2025-01-02,9000,9200,8950,9125.50,1250000,contoh-sumber,2025-01-02T16:00:00+07:00
```

Angka di atas hanya contoh format, bukan data pasar. Dari folder backend jalankan `.\.venv\Scripts\python.exe -m scripts.market.import_market lokasi-file.csv`. Baris yang sama berdasarkan simbol, tanggal, dan sumber dilewati; data lama tidak ditimpa. Impor dibatasi 10.000 baris dan memerlukan timestamp dengan zona waktu. Endpoint `GET /api/v1/market/overview` memerlukan permission `market.view` dan mengembalikan harga penutupan terakhir per simbol/sumber, sumber, waktu sumber, waktu impor, serta status `historical`. Tidak ada klaim harga realtime pada endpoint historis ini.

### Sinkronisasi OHLCV dari Api.co.id

Adapter Daily memakai `GET https://use.api.co.id/idx/v2/chart/daily/{symbol}` dan header `x-api-co-id`. Konfigurasi development dibaca dari `DEVELOPMENT_IDX_API_BASE_URL` dan `DEVELOPMENT_IDX_API_KEY` pada `.env`; jangan memakai nama variabel tanpa prefix environment, jangan menaruh key di frontend, dan jangan commit file `.env`. Paket Free mencantumkan akses Daily OHLCV, 500 hit sukses per bulan, serta batas 30 request/menit. Satu simbol memerlukan minimal satu request; setiap halaman cursor tambahan adalah request tambahan. Endpoint Daily mendukung histori harian dan parameter `from`/`to`; adapter membatasi satu halaman secara default agar kuota tidak terkuras tanpa sengaja. Data provider disalurkan pihak ketiga (Laboon.id), bukan data resmi BEI; verifikasi kualitas, cakupan, lisensi, dan kelayakan penggunaan sebelum keputusan transaksi.

Untuk menguji satu ticker saja dari PowerShell:

```powershell
.\\.venv\\Scripts\\python.exe -m scripts.market.sync_market BBCA
```

Rentang tanggal opsional dan batas halaman dapat ditentukan secara eksplisit:

```powershell
.\\.venv\\Scripts\\python.exe -m scripts.market.sync_market BBCA --from 2025-01-01 --to 2026-11-25 --max-pages 1
```

Setiap bar OHLCV divalidasi lalu di-upsert ke `market_close` dengan sumber `api.co.id`; snapshot indikator dihitung ulang dalam transaksi yang sama. Jika provider mengirim `data.meta.as_of`, nilai itu dipakai sebagai waktu sumber. Jika tidak, timestamp hanya menandai awal tanggal pasar (WIB), bukan waktu publikasi yang presisi. Sinkronisasi hanya berjalan saat perintah dijalankan; belum ada scheduler otomatis.

## Portofolio manual

Menu Portofolio menyimpan catatan pribadi, tidak mengirim order broker. Akun memerlukan saldo awal; transaksi BUY mengurangi kas sebesar harga dikali jumlah saham ditambah fee, dan SELL menambah kas sebesar nilai penjualan dikurangi fee. Saldo dan jumlah saham tidak boleh negatif. Perhitungan memakai Decimal dengan dua angka desimal (pembulatan `ROUND_HALF_UP` saat alokasi biaya). Nilai posisi menggunakan **weighted average cost**: fee pembelian masuk biaya perolehan; penjualan mengurangi biaya secara proporsional, sedangkan fee penjualan mengurangi laba/rugi terealisasi. Saat seluruh posisi dijual, seluruh sisa biaya dialokasikan. Nominal dinyatakan dalam rupiah dan jumlah dalam lembar saham.

Setiap transaksi memiliki `request_id` UUID untuk menghindari pencatatan ganda pada retry, dan server mengunci portofolio selama pembaruan saldo/posisi serta menyimpan histori. API tidak menerima pemilik dari client, dan membutuhkan `portfolio.view` atau `portfolio.manage`. Koreksi/reversal didukung melalui entri pembalik yang mempertahankan baris asli dan mencatat audit. Migrasi `020_portfolio_reversal` menambahkan kolom dan tabel yang dibutuhkan; pada database lokal terakhir yang tercatat, migrasi ini belum diterapkan (database masih di revision `019_user_settings`). Karena migrasi mengubah skema database aktif, tinjau dan jalankan secara manual setelah backup serta rekonsiliasi kesiapan. Jangan menganggap fitur reversal siap dipakai sebelum revision database mencapai `020_portfolio_reversal`. Fitur transaksi bertanggal lampau, corporate action, impor, harga pasar otomatis, dan rekonsiliasi broker tetap belum tersedia.

Header dan sidebar mengikuti pola navigasi FDS. Tema terang/gelap disimpan pada akun setelah pengguna mengubahnya, dengan preferensi browser sebagai nilai awal bila belum disetel. Ikon notifikasi menampilkan riwayat dan jumlah belum dibaca untuk akun aktif. Notifikasi transaksi dicatat bersama transaksi portofolio; daftar diperbarui melalui WebSocket dengan pemeriksaan database sekitar setiap 10 detik; REST memulihkan data saat tersambung kembali dan sebagai cadangan tiap 30 detik pada halaman aktif.


## Notifikasi dalam aplikasi

Jika notifikasi dalam aplikasi telah diaktifkan, setiap transaksi saham atau mutasi kas portofolio yang berhasil menciptakan satu notifikasi untuk pemiliknya; retry dengan ID sama tidak membuat notifikasi baru. `GET /api/v1/notifications` mendukung `limit` dan `offset` serta mengembalikan jumlah belum dibaca. `PATCH /api/v1/notifications/{id}/read` menandai notifikasi milik akun sendiri; endpoint memerlukan izin `notification.manage` dan perubahan membutuhkan origin tepercaya. Notifikasi Telegram dan WhatsApp belum diimplementasikan.

## Kalkulator risiko

Menu Kalkulator Risiko dan `POST /api/v1/risk/position-size` memberikan estimasi posisi long saja; endpoint memerlukan sesi dan permission `risk.calculate`. Form menampilkan risiko, alokasi, fee, dan slippage dalam persen (isi `1` untuk 1%); frontend mengonversinya secara eksak ke fraksi API, misalnya `0.01`. Nominal menerima titik atau koma sebagai desimal tanpa pemisah ribuan, maksimal dua desimal. Persentase menerima maksimal empat desimal. Validasi lokal memeriksa stop di bawah entry, batas persen, serta jumlah saham/lot bulat; backend tetap memvalidasi semua masukan. Hasil dihapus ketika parameter berubah dan form menyediakan Reset. Angka bawaan hanyalah contoh yang bisa diubah, bukan tarif broker, kepastian likuiditas, atau rekomendasi investasi.

Perhitungan memakai harga beli efektif `entry × (1 + slippage) × (1 + fee beli)` dan harga stop efektif `stop × (1 - slippage) × (1 - fee jual)`. Lot maksimum adalah nilai terendah dari batas anggaran risiko (`ekuitas × fraksi risiko`), kas, anggaran alokasi (`ekuitas × fraksi alokasi`), dan jumlah saham likuid yang dimasukkan, masing-masing dibulatkan ke bawah dalam satuan lot. Nilai tampil dua desimal. Estimasi belum memperhitungkan posisi yang sudah ada, total paparan, konsentrasi sektor, perubahan harga pasar, gap, partial fill, atau biaya lain; hasilnya tidak menjamin batas kerugian aktual dan tidak membuat order.


## Mutasi kas dan keamanan akun

Setoran/penarikan kas dicatat secara manual di menu Portofolio dan tidak memindahkan dana sungguhan. Nilai harus positif; penarikan tidak boleh melebihi saldo. Riwayat mutasi tidak dihapus oleh aplikasi dan memakai request UUID untuk mencegah retry ganda. API `GET` dan `POST /api/v1/portfolios/{id}/cash-entries` dibatasi pemilik, permission, dan origin untuk perubahan.

Pada menu Keamanan Akun pengguna dapat mengganti sandi dengan memverifikasi sandi lama. Setelah perubahan, semua sesi lain dicabut; sesi saat ini tetap aktif. Login dan perubahan sandi diserialisasi pada akun agar login bersamaan memakai sandi lama tidak membuat sesi setelah pencabutan. API `POST /api/v1/auth/password/change` memakai sesi, origin, batas percobaan dan permission akun. Reset sandi yang terlupa belum tersedia.

## Penelusuran data historis

Menu Data Saham menampilkan simbol yang ada pada hasil impor, bukan master emiten resmi. Pengguna dapat melihat penutupan berdasarkan simbol, rentang tanggal, dan sumber. `GET /api/v1/stocks` mengembalikan simbol yang tersimpan dan `GET /api/v1/stocks/{symbol}/prices` menerima `start`, `end`, `source`, `limit` dan `offset`. Kedua endpoint memerlukan `market.view`; data memiliki status historis dan provenance, tanpa mengklaim harga realtime.

## Indikator historis dasar

Pada halaman Data Saham, tombol Indikator menghitung SMA 5/20/50/200, EMA 9/21/50, RSI 14 Wilder, dan MACD 12/26/9 dari paling banyak 250 observasi penutupan terakhir satu sumber. EMA dimulai dari SMA periode awal; RSI datar bernilai 50. Semua perhitungan menggunakan Decimal dan pembulatan 6 desimal. Hasil kurang data ditampilkan kosong, bukan nol. Perhitungan memakai histori terbaru sumber tersebut, bukan filter tanggal tabel, dan tidak menghasilkan sinyal atau keputusan. `GET /api/v1/stocks/{symbol}/indicators?source=...` memerlukan `market.view`. Indikator ini belum merupakan backtest point-in-time.

## Paper trading (simulasi)

Menu Latihan Trading (Paper Trading) terpisah dari portofolio manual dan tidak terhubung broker. Pengguna membuat akun dengan kas virtual dan mengatur fee, slippage, batas risiko per transaksi, batas total risiko, alokasi per saham, lot, dan jumlah posisi. Nilai default adalah ilustrasi, bukan tarif broker atau aturan bursa yang diverifikasi. Pengaturan akun belum dapat diubah setelah dibuat.

Harga referensi dan batas jumlah saham likuid dimasukkan manual oleh pengguna, bukan harga bursa. Fill beli disimulasikan pada `harga × (1 + slippage)` dan jual pada `harga × (1 - slippage)`, dibulatkan 2 desimal; fee dihitung atas nilai fill dan dibulatkan 2 desimal. Beli mensyaratkan stop di bawah harga referensi dan melewati pemeriksaan deterministik lot, likuiditas input, kas, jumlah posisi, alokasi, risiko transaksi, dan risiko seluruh posisi terbuka. Risiko stop memakai harga stop setelah slippage dan fee jual. Sebagai pendekatan, ekuitas dihitung dari kas ditambah biaya perolehan posisi, bukan valuasi pasar. Batas likuiditas dan harga tidak diverifikasi otomatis. Stop hanya parameter estimasi: tidak ada eksekusi stop otomatis dan gap dapat menyebabkan kerugian berbeda dari estimasi.

Pembelian baru untuk simbol yang masih memiliki posisi ditolak; tutup posisi terlebih dahulu. Penjualan sebagian didukung dalam kelipatan lot dan mengalokasikan biaya serta risiko secara proporsional. Order diisi langsung sebagai simulasi; belum ada order tertunda, pembatalan, corporate action, data realtime, perhitungan konsentrasi sektor, atau integrasi langsung dengan modul backtest. Pengiriman ulang dengan request UUID yang sama tidak menduplikasi order. Endpoint `/api/v1/paper/accounts` dan turunannya memerlukan permission serta selalu terikat pengguna yang login.

## Valuasi historis portofolio

`GET /api/v1/portfolios/{id}/valuation?source=...` dan panel di menu Portofolio memakai penutupan historis terbaru untuk setiap posisi dari satu sumber yang diminta pengguna. Harga, tanggal pasar, timestamp sumber, timestamp impor dan P/L belum terealisasi ditampilkan per posisi. Valuasi memakai snapshot database konsisten. Bila ada harga posisi yang hilang, total nilai, P/L total dan estimasi ekuitas dikosongkan agar data parsial tidak dianggap lengkap. P/L belum mengurangi fee jual; harga tidak realtime. Sistem belum memverifikasi mata uang harga atau kecocokan emiten: pengguna harus memastikan data impor memakai rupiah dan simbol yang tepat.

## Berita GDELT

Menu Berita menampilkan judul dan tautan yang tersimpan, tanpa menyalin isi artikel. Sumber: [The GDELT Project](https://www.gdeltproject.org/). `source_seen_at` adalah waktu teramati oleh GDELT, bukan waktu publikasi; `fetched_at` adalah waktu aplikasi menyimpan hasil. Data tidak dijamin lengkap atau realtime. Periksa ketentuan penerbit sebelum penggunaan ulang konten.

Sinkronisasi berjalan secara eksplisit dan terpisah dari request halaman. Di folder backend, jalankan `.\.venv\Scripts\python.exe -m scripts.news.sync_news "Indonesia saham"` menggunakan jaringan yang dapat mengakses GDELT. Satu percobaan maksimal 50 hasil dari 24 jam terakhir; batas 30 detik antar percobaan ditegakkan di database, timeout dibatasi, dan data lama tetap tersimpan ketika gagal. Worker terpisah opsional dapat dijalankan dengan `.\.venv\Scripts\python.exe -m scripts.news.news_worker --query "Indonesia saham" --interval-minutes 15`; interval minimum lima menit dan worker harus dikelola sebagai satu proses. Worker tidak dimulai otomatis oleh server web. Endpoint `GET /api/v1/news` membaca cache, memerlukan `news.view`, dan menyediakan status sinkronisasi. Belum ada sentiment, pemetaan saham, atau sinyal berita.


## Administrasi pengguna dan role

Akun baru dan akun yang sudah ada tetap ber-role User. Untuk menetapkan Super Admin pertama, jalankan `.\.venv\Scripts\python.exe -m scripts.admin.bootstrap_admin` dari folder backend, lalu masukkan email akun aktif dan sandinya langsung di terminal. Bootstrap hanya bekerja ketika belum ada Super Admin aktif; tindakan ini dicatat dalam audit. Jangan kirim sandi melalui chat.

Menu Pengguna dan Role hanya muncul untuk akun dengan `user.view`; penggantian role dan permission memerlukan `role.manage` yang diverifikasi kembali di backend. Perubahan berlaku kepada semua pengguna yang memiliki role terkait, dicatat di `role_audit`, dan meminta konfirmasi. Super Admin aktif terakhir serta permission dasarnya dilindungi. Akun dapat dinonaktifkan dengan permission `user.update`; semua sesi akun tersebut dicabut. Audit administrasi tersedia dengan permission `system.audit`. Pendaftaran pengguna masih melalui halaman login.

## Multi-strategy backtest point-in-time (research only)

Menu Backtest menjalankan strategi long/cash SMA 5/20 (`sma_5_20_point_in_time_v3`), EMA 9/21 (`ema_9_21_point_in_time_v1`), atau RSI 14 mean-reversion (`rsi_14_reversion_point_in_time_v1`) untuk satu simbol dan satu sumber, selama maksimal 730 hari. Sinyal hanya memakai bar yang telah tersedia sebelum tengah malam Asia/Jakarta pada hari eksekusi. Bar eksekusi/valuasi hanya dipakai jika timestamp sumber dan waktu impor tersedia paling lambat tengah malam hari berikutnya. Data historis yang baru diimpor belakangan tidak dianggap tersedia di masa lalu; hasil dapat berstatus tidak lengkap dan metrik total dikosongkan. Hasil menyertakan return, CAGR, volatilitas, Sharpe risk-free nol, drawdown, benchmark buy-and-hold, win rate, profit factor, realized P/L, dan exposure. Seluruhnya simulasi research, bukan eksekusi broker atau rekomendasi.

Beli saat SMA 5 melintasi ke atas SMA 20, dengan ukuran dari kalkulator risiko deterministik berdasarkan penutupan terakhir yang sudah diketahui dan limit pada harga tersebut. Fill hipotetis menggunakan penutupan hari simulasi berikutnya plus slippage dan hanya diterima jika tidak melebihi limit. Jual saat persilangan turun atau stop teramati dari penutupan yang telah diketahui, dengan fill hipotetis penutupan berikutnya dikurangi slippage. Stop bukan eksekusi intraday dan gap dapat memperbesar kerugian. Fee, slippage, lot, risiko dan batas likuiditas manual dicatat; belum ada data volume aktual, antrean order, dividen, corporate action, pajak, survivorship bias atau verifikasi kalender bursa. Ekuitas akhir menandai posisi terbuka pada penutupan terakhir tanpa fee jual hipotetis. Hasil bukan prediksi atau jaminan.

Hasil, parameter, versi strategi dan hash dataset disimpan per pengguna; `POST /api/v1/backtests` membutuhkan UUID idempoten serta permission `backtest.run` dan `market.view`. Satu backtest per pengguna dapat berjalan bersamaan dan ada jeda 5 detik antar-run baru. Grafik SVG bersifat ilustrasi; angka resmi diambil dari respons desimal. Grafik TradingView yang disebut dalam rancangan belum terintegrasi.


## WebSocket notifikasi

`/api/v1/ws/notifications` menerima cookie sesi dan memeriksa origin, sesi serta `notification.manage`. Backend membatasi 50 koneksi per proses dan memeriksa perubahan/validitas sesi sekitar setiap 10 detik; ini bukan jaminan realtime. Socket hanya mengirim pemberitahuan perubahan, bukan isi atau token. Setelah tersambung kembali, frontend mengambil riwayat melalui REST untuk memulihkan data yang terlewat. Sesi yang dicabut ditolak pada pemeriksaan berikutnya. Vite meneruskan WebSocket selama development; reverse proxy production harus dikonfigurasi untuk upgrade WebSocket.

## Stock Screener

Screener menyediakan lima strategi: Trend Following (close > SMA 20, SMA 20 > SMA 50, MACD line > signal), Momentum (RSI 14 50–70 dan MACD histogram positif), Breakout (close menembus high 20 sesi sebelumnya), Volume Spike (volume terbaru minimal 2× rata-rata 20 sesi sebelumnya), dan Custom Screener (kombinasi kriteria yang diizinkan). Semua strategi membaca satu sumber data per pencarian.

Migrasi `021_market_screener` menambah kolom OHLCV dan tabel `market_indicator` untuk menyimpan snapshot indikator per simbol/sumber. Migrasi ini bergantung pada `020_portfolio_reversal`; keduanya belum diterapkan ke database lokal pada catatan terakhir. Setelah backup dan persetujuan, periksa `alembic current` lalu rencanakan upgrade secara manual. Jangan menjalankan migrasi otomatis dari aplikasi.

Setelah migrasi diterapkan, `scripts.market.import_market` memperbarui snapshot untuk simbol/sumber yang diimpor. Untuk mengisi snapshot data lama satu kali, jalankan `.\\.venv\\Scripts\\python.exe -m scripts.market.refresh_market_indicators`. Perintah tersebut membaca histori maksimum 250 observasi per simbol/sumber dan menyimpan hasil perhitungan. Request `POST /api/v1/screener/run` hanya membaca snapshot database, dibatasi 25 simbol per batch, memerlukan `market.view` dan origin tepercaya. Data yang kurang tidak dianggap memenuhi filter; indikator tanpa OHLCV tidak tersedia. Ini hanya filter historis, bukan sinyal, probabilitas, atau rekomendasi.

## Kalender ekonomi

Kalender memakai data yang diimpor operator dari sumber yang memiliki izin. Impor dengan `.\.venv\Scripts\python.exe -m scripts.importers.import_calendar file.csv` dari folder backend. Contoh format (data ilustrasi, bukan jadwal sesungguhnya):

```csv
title,region,scheduled_at,importance,source,source_url
Contoh peristiwa,Indonesia,2026-12-01T10:00:00+07:00,high,Sumber contoh,https://example.com/event
```

Tanggal wajib memiliki zona waktu dan `importance` adalah `low`, `medium`, atau `high`. Impor atomik maksimal 10.000 baris dan melewati duplikat tanpa menimpa data. `GET /api/v1/calendar` memerlukan `market.view`, maksimal rentang 366 hari, dan mengembalikan sumber serta waktu impor. UI menampilkan WIB dan default 90 hari ke depan. Jadwal belum diverifikasi atau diperbarui otomatis; cek kembali ke sumber.

## Data fundamental point-in-time

Metrik fundamental hanya berasal dari CSV yang diimpor operator, tidak diverifikasi otomatis. Jalankan `.\.venv\Scripts\python.exe -m scripts.importers.import_fundamentals file.csv` dari backend. Format contoh berikut hanya ilustrasi, bukan data emiten:

```csv
symbol,fiscal_period,metric,value,unit,source,source_url,available_at
BBCA,2023-12-31,revenue,1000,IDR,Sumber contoh,https://example.com/report,2024-04-01T10:00:00+07:00
```

Metrik yang diterima: `revenue`, `net_income`, `assets`, `liabilities`, `equity`, `eps`, `per`, `pbv`, `roe`, `der`, `revenue_growth`, `earnings_growth`, `dividend`. Unit dan timestamp ketersediaan harus disediakan secara benar oleh operator. Versi dengan waktu ketersediaan berbeda disimpan terpisah; duplikat dilewati. Import maksimal 10.000 baris dan atomik. `GET /api/v1/stocks/{symbol}/fundamentals` memerlukan `market.view` dan mendukung `source`, `as_of`, `limit`, `offset`. Hanya versi yang waktu ketersediaan **dan** waktu impor telah lewat pada `as_of` yang ditampilkan, sehingga impor terlambat tidak dianggap tersedia di masa lalu. UI menampilkan sumber, waktu tersedia dan impor; belum menghitung rasio atau rekomendasi.


## Pengaturan notifikasi

Notifikasi dalam aplikasi bersifat opt-in dan awalnya nonaktif. Aktifkan atau matikan di menu Keamanan Akun; mematikan pengaturan menghentikan pembuatan notifikasi baru tanpa menghapus riwayat. Pilihan disimpan per pengguna dan perubahannya dicatat. `GET`/`PUT /api/v1/notification-settings` memerlukan sesi dan `notification.manage`; perubahan memeriksa origin. Channel Telegram dan WhatsApp belum tersedia.

## Model riset (belum untuk prediksi)

Registry model tersedia untuk pengguna berizin `model.manage`. Training baseline logistik berjalan di luar proses web, contohnya:

```powershell
.\.venv\Scripts\python.exe -m scripts.research.train_model --symbol BBCA --source "nama-sumber" --version "baseline-v1"
```

Opsional `--cutoff` menerima timestamp ISO 8601 dengan zona waktu, tidak boleh di masa depan. Training membutuhkan minimal 100 sampel point-in-time dengan label matang dan kedua kelas pada train maupun test. Fitur memakai return 5/20 observasi dan rasio SMA 5/20; target adalah arah penutupan lima observasi ke depan tanpa biaya. Data fitur harus tersedia sebelum tengah malam WIB setelah tanggal observasi. Pemisahan 80/20 berdasarkan waktu dengan purge label yang tumpang tindih, serta normalisasi yang dipelajari hanya dari data train. Dataset, versi fitur, cutoff, hyperparameter, hash artifact, jumlah sampel dan metrik agregat holdout dicatat.

Ini hanya baseline riset satu simbol/sumber dengan satu holdout, belum walk-forward, belum dikalibrasi dan belum memakai model pretrained. Tidak ada model yang dilatih otomatis, tidak ada inference atau confidence untuk pengguna, dan hasil bukan rekomendasi. Import data historis belakangan umumnya tidak memenuhi ketersediaan point-in-time; kebutuhan data dan hak penggunaan harus dipenuhi sebelum training.

Notifikasi juga mendukung `POST /api/v1/notifications/read-all` untuk menandai semua notifikasi milik akun aktif sebagai dibaca. Perubahan memerlukan origin tepercaya dan `notification.manage`; UI meminta konfirmasi.

## Status data dashboard

`GET /api/v1/system/data-status` memerlukan `market.view` dan mengembalikan waktu impor pada catatan ber-ID terakhir untuk harga historis, fundamental dan kalender, serta status sinkronisasi GDELT. Waktu impor bukan waktu harga realtime atau jaminan cakupan data.


## Sesi login

Menu Keamanan Akun menampilkan sesi aktif milik pengguna dan menyediakan pencabutan dengan konfirmasi. Identitas sesi menggunakan UUID acak dan token tidak ditampilkan. `GET /api/v1/auth/sessions` dan `DELETE /api/v1/auth/sessions/{id}` memerlukan sesi serta `account.view`; pencabutan memeriksa origin dan kepemilikan. Pencabutan sesi saat ini menghapus cookie dan membawa pengguna ke halaman login. Informasi perangkat belum tersedia.

Grafik penutupan historis pada halaman Data Saham ditampilkan per sumber dan per halaman hasil; grafik SVG hanya visualisasi dan tidak memverifikasi mata uang harga. Saat menjalankan backtest dalam rupiah, pengguna wajib memastikan data yang diimpor memang berdenominasi rupiah dan simbolnya tepat.

Konfigurasi lokal saat ini hanya mengaktifkan database development `newbie_stocks`. `TEST_DATABASE_URL` dan `PRODUCTION_DATABASE_URL` dikosongkan; memilih environment tersebut akan memerlukan konfigurasi terpisah dan tidak otomatis memakai data aplikasi.


## Tema per akun

Pilihan tema pada header disimpan per pengguna melalui `GET`/`PUT /api/v1/settings`, dengan permission `settings.manage` dan pemeriksaan origin untuk perubahan. Sebelum pengguna memilih tema, aplikasi memakai preferensi browser. Perubahan tema dicatat di `user_setting_audit`; nilai pengguna lain tidak dapat diubah melalui request.


### Sinkronisasi OHLCV terjadwal dan freshness

Worker market berjalan terpisah dari FastAPI dan hanya memproses ticker yang disebut eksplisit. Jalankan dari root backend, idealnya setelah sesi perdagangan dan setelah provider memperbarui candle harian:

```powershell
# Satu siklus untuk ticker yang dipilih
.\.venv\Scripts\python.exe -m scripts.market.market_data_worker BBCA BBRI --run-once

# Worker berulang; langsung menjalankan siklus pertama, lalu setiap 24 jam
.\.venv\Scripts\python.exe -m scripts.market.market_data_worker BBCA BBRI --interval-minutes 1440
```

Interval minimum 60 menit, default 1440 menit. Maksimum 50 ticker per worker; default satu halaman per ticker untuk mengendalikan kuota. Setiap halaman memakai request provider. Jalankan hanya satu instance worker terkelola. Hentikan dengan Ctrl+C. Worker tidak otomatis aktif ketika API FastAPI dimulai.

Status sinkronisasi worker dicatat pada `provider_sync` untuk provider `api.co.id`. Endpoint terproteksi `GET /api/v1/market/data-status?source=api.co.id&stale_after_days=5` menampilkan tanggal candle terakhir, waktu fetch, status fresh/stale, dan status siklus worker. Endpoint hanya membaca database dan tidak menghubungi provider. Ambang freshness default lima hari kalender untuk memberi toleransi akhir pekan/libur; sesuaikan melalui parameter 1–30 hari.

Kuota tidak dapat dijamin habis pada angka tertentu: jumlah request bergantung ticker dan halaman yang diambil. Hindari memasukkan seluruh saham tanpa kebutuhan. Sinkronisasi harian bukan feed real-time.

## Fundamental Scoring

Endpoint `GET /api/v1/stocks/{symbol}/fundamentals/score` menghasilkan skor heuristik 0–100 per sumber dari ROE, growth, DER, PER, dan PBV yang benar-benar diimpor. Sumber tidak dicampur. Nilai hanya dihitung jika minimal dua kategori tersedia; selain itu `score` bernilai null. Unit yang tidak dikenali dan metrik yang tidak tersedia tidak dinilai. Ambang adalah heuristik awal, belum disesuaikan sektor, dan bukan sinyal BUY/HOLD/SELL atau rekomendasi. Detail bobot, ambang, cakupan, dan caveat ada di `docs/FUNDAMENTAL_SCORING.md`.

## Ringkasan fundamental point-in-time

Endpoint `GET /api/v1/stocks/{symbol}/fundamentals/summary` menampilkan satu observasi terakhir untuk setiap kombinasi metrik dan sumber berdasarkan periode fiskal, waktu ketersediaan, serta waktu impor. Parameter `source` dan `as_of` opsional; `as_of` wajib memiliki zona waktu dan tidak boleh berada di masa depan. Data yang baru diimpor setelah waktu acuan tidak akan muncul. Periode antar-metrik dapat berbeda dan nilai tetap mengikuti sumber aslinya; endpoint tidak mengarang rasio atau memberi rekomendasi. Fitur ini memakai tabel `stock_fundamental` dari migrasi `015_fundamental`, sehingga tidak menambah migrasi.

## Pemilihan sumber data

Backend menyediakan `GET /api/v1/market/sources?data_type=prices` dan `data_type=fundamentals` untuk menampilkan **sumber yang benar-benar sudah memiliki data tersimpan**. Hasil menyertakan jumlah observasi, periode awal/terakhir, dan waktu impor terakhir. Filter sumber pada endpoint harga dan fundamental menerima ID sumber yang dipilih; nilai kosong berarti seluruh sumber. Sumber fundamental dapat berasal dari impor CSV dan nama sumber dicatat sesuai asal data, bukan diasumsikan dari nama file.

Adapter sinkronisasi OHLCV harian tersedia untuk Api.co.id dan Yahoo Finance melalui `yfinance`; default tetap Api.co.id, sedangkan Yahoo dipilih secara eksplisit dengan `--source yahoo.finance`. Yahoo bukan API resmi, bukan realtime, dan penggunaan `yfinance` ditujukan untuk personal/riset; jangan gunakan untuk redistribusi atau komersialisasi tanpa hak yang sesuai. Data Yahoo disimpan raw (`auto_adjust=False`), sehingga corporate action dapat menimbulkan diskontinuitas. Pemilihan sumber tersedia di halaman Data Saham, Screener, dan Fundamental; masing-masing menampilkan sumber yang benar-benar sudah diimpor untuk jenis datanya. Sumber baru tidak akan ditampilkan sebagai tersedia sebelum ada observasi yang benar-benar tersimpan. Dataset pihak ketiga atau situs IDX belum otomatis terintegrasi; setiap adapter perlu validasi lisensi, kualitas, simbol, penyesuaian corporate action, dan freshness terlebih dahulu.



## Preferensi sumber data

Pengguna dapat menyimpan sumber default harga/teknikal dan fundamental per akun melalui halaman Sumber Data. Preferensi hanya mengatur pilihan awal filter; sumber yang berbeda tetap dipisahkan dan tidak dicampur. Endpoint pengaturan memvalidasi bahwa sumber yang dipilih memang sudah memiliki data tersimpan. Detail API dan migrasi ada di [`docs/SOURCE_PREFERENCES.md`](docs/SOURCE_PREFERENCES.md). Migrasi `022_source_preferences` bergantung pada `021_market_screener` dan `020_portfolio_reversal`; periksa revision database dan backup sebelum menjalankan migrasi.


## Perbandingan sumber harga

Menu Perbandingan Sumber dan endpoint `GET /api/v1/stocks/{symbol}/prices/compare` membandingkan harga penutupan dua sumber pada tanggal yang sama, menampilkan sesi yang hilang dan selisih absolut/persentase. Hasil hanya pemeriksaan historis; tidak menganggap provider yang berbeda otomatis salah, tidak merata-ratakan harga, dan bukan sinyal transaksi. Detail perhitungan dan batasan ada di [`docs/SOURCE_COMPARISON.md`](docs/SOURCE_COMPARISON.md).


## Impor fundamental dengan provenance

Impor laporan fundamental melalui `scripts.importers.import_fundamentals` mendukung validasi awal `--dry-run`, pengecekan label sumber, URL dokumen, waktu publikasi (`available_at`), waktu pengambilan (`fetched_at`), dan deduplikasi observasi identik. Panduan format CSV, penggunaan sumber resmi, dan batas ekstraksi XBRL/PDF ada di [`docs/FUNDAMENTAL_IMPORT.md`](docs/FUNDAMENTAL_IMPORT.md).


## Fondasi ingestion XBRL IDX

Backend menyediakan parser read-only untuk instance XBRL XML lokal melalui `scripts.xbrl.parse_xbrl`. Parser mempertahankan QName konsep, context/periode, dimensi, unit, nilai mentah, decimals/precision, hash file, dan provenance filing. Parser tidak mengunduh dokumen, tidak menulis database, tidak melakukan mapping akun, dan tidak menghasilkan metrik fundamental atau sinyal transaksi. Panduan penggunaan, batasan, dan rancangan migrasi ada di [docs/XBRL_INGESTION.md](docs/XBRL_INGESTION.md).

Migration `023_xbrl_ingestion` menyiapkan tabel dokumen dan fakta mentah. Audit lokal 29 November 2026 pada revision037 memastikan kedua tabel sudah ada, kosong, dan belum dipakai runtime. Draft penghapusannya menunggu persetujuan; lihat [rencana penyederhanaan DB](docs/DB_SIMPLIFICATION_PLAN_2026-11-29.md). Hasil parser tetap berstatus `parsed_unmapped` sampai mapping taxonomy versi/entry point direview.


## Katalog taxonomy XBRL

`scripts.xbrl.catalog_xbrl_taxonomy` membaca ZIP taxonomy lokal tanpa ekstraksi file atau akses jaringan, lalu menghasilkan katalog konsep, label, relasi schema/linkbase, serta metadata dan deklarasi entry point dari `taxonomyPackage.xml` bila tersedia. Resolver locator, dokumen entry point, dan referensi schema dibatasi ke anggota ZIP lokal; QName `type`/`substitutionGroup` menyertakan bentuk ter-resolve, dan katalog mempertahankan metadata dimensi/hypercube serta atribut definition arc. Relationship set dikelompokkan berdasarkan role/arcrole; standard XBRL Dimensions arcs diklasifikasikan memakai QName taxonomy, termasuk typedDomainRef; resolver terbatas menerapkan priority/prohibition dan traversal targetRole untuk membentuk jalur dimensi/member, tanpa mengklaim validasi hypercube penuh. Context instance lokal juga dapat dibaca termasuk periode serta dimensi eksplisit/typed; validator struktural awal memeriksa QName dimension/member, duplicate dimension, domain/member network, default member, dan typedDomainRef. Pemeriksaan applicability hypercube terhadap konsep fakta belum dilakukan. Output tetap `taxonomy_catalog_unreviewed`; belum ada mapping fundamental. Panduan dan batasannya ada di [docs/XBRL_TAXONOMY_CATALOG.md](docs/XBRL_TAXONOMY_CATALOG.md).


## Evaluasi applicability fakta dan hypercube XBRL

`scripts.xbrl.validate_xbrl_applicability` menggabungkan JSON hasil parser instance dengan katalog taxonomy lokal untuk menghubungkan QName fakta (kandidat primary item), context, relasi `all`/`notAll`, hypercube, dan dimensi. Pemeriksaan awal meliputi contextElement, required/default dimensions, explicit member pada jaringan dimensi, `usable=false`, dan dimensi tambahan pada closed hypercube. Hasil per fakta memisahkan invalid, unknown, dan structurally_satisfied. Ini bukan validator XBRL penuh, bukan mapping fundamental, dan tidak boleh digunakan langsung untuk scoring atau sinyal transaksi. Tool hanya membaca file lokal dan tidak mengakses database/jaringan. Panduan: [docs/XBRL_FACT_HYPERCUBE.md](docs/XBRL_FACT_HYPERCUBE.md).


## Review normalisasi fakta XBRL

`scripts.xbrl.review_xbrl_facts` membuat signature context/unit/periode dan menandai metadata nilai serta kelompok duplicate facts untuk review sebelum mapping fundamental. Nilai raw tidak diubah, tidak ada pembulatan/konversi unit, dan duplicate group bukan keputusan valid/invalid. Tool lokal/read-only tanpa DB/jaringan. Panduan: [docs/XBRL_FACT_NORMALIZATION.md](docs/XBRL_FACT_NORMALIZATION.md).


## Registry mapping akun XBRL per sektor

`scripts.xbrl.validate_xbrl_mapping_registry` memeriksa struktur registry mapping konsep taxonomy ke metrik fundamental per sektor, mengikat registry ke fingerprint katalog konsep, dan mensyaratkan evidence/reviewer/unit/dimensions policy untuk status approved. Tidak ada mapping IDX yang diisi tanpa bukti taxonomy dan filing. Mapping yang belum approved tidak eligible untuk runtime. Tool hanya validasi file lokal, tidak mengaktifkan mapping atau menulis database. Panduan: [docs/IDX_XBRL_SECTOR_MAPPING.md](docs/IDX_XBRL_SECTOR_MAPPING.md).


## Review IDX XBRL issuer entry point

`scripts.xbrl.review_idx_entry_points` memeriksa file CSV assignment emiten ke delapan entry point taxonomy IDX, termasuk tanggal efektif dan provenance. Hasil selalu `needs_review` dan tidak eligible untuk runtime sampai diverifikasi terhadap daftar resmi. Entry point pelaporan XBRL dipisahkan dari klasifikasi sektor IDX-IC. Panduan: [docs/IDX_XBRL_ENTRY_POINT_REVIEW.md](docs/IDX_XBRL_ENTRY_POINT_REVIEW.md).


## Fundamental metric dictionary for XBRL review

`config/fundamental_metric_dictionary.json` mendefinisikan semantik internal untuk seluruh kode metrik yang diterima importer fundamental. Jalankan `scripts.xbrl.validate_fundamental_metric_dictionary` terhadap registry untuk memblokir pemetaan langsung bagi metrik turunan atau metrik yang definisinya belum tuntas. Ini bukan registry mapping akun IDX; semua hasil tetap perlu review akuntansi dan tidak eligible runtime. Lihat [docs/FUNDAMENTAL_METRIC_DICTIONARY.md](docs/FUNDAMENTAL_METRIC_DICTIONARY.md).


## Sector accounting review policy for XBRL

`config/xbrl_sector_accounting_review_policy.json` provides review checklists for banking, insurance, securities, financing, and non-financial operating issuers. These are accounting review archetypes, **not official IDX-IC sector codes** and not issuer classifications. The XBRL mapping validator accepts `--sector-policy` and requires effective-dated issuer classification and accounting evidence before a mapping can be marked reviewed. It never enables runtime mappings. See [docs/XBRL_SECTOR_ACCOUNTING_REVIEW.md](docs/XBRL_SECTOR_ACCOUNTING_REVIEW.md).


## XBRL filing scope review

`scripts.xbrl.review_xbrl_filing_scope` memeriksa metadata filing yang dipasangkan dengan hash SHA-256 dokumen asli dari output parser. Tool membedakan annual/interim, consolidated/standalone, audited/reviewed/unaudited, original/restated, periode, taxonomy version, dan entry point. Ia hanya membentuk grup kandidat perbandingan yang benar-benar sebanding secara metadata; tidak memilih filing otomatis dan seluruh hasil runtime-ineligible. Panduan: [docs/XBRL_FILING_SCOPE_REVIEW.md](docs/XBRL_FILING_SCOPE_REVIEW.md).


## XBRL interim period reconciliation

`scripts.xbrl.review_xbrl_interim_periods` meninjau context durasi kumulatif YTD dan menghasilkan kandidat delta antar-periode dengan provenance dan waktu publikasi kedua filing. Delta tidak disetujui sebagai nilai kuartal secara otomatis. Tambahkan `fiscal_year_start` dan `period_basis` pada manifest. Panduan: [docs/XBRL_INTERIM_PERIOD_RECONCILIATION.md](docs/XBRL_INTERIM_PERIOD_RECONCILIATION.md).


## XBRL TTM candidate review

`scripts.xbrl.review_xbrl_ttm` menyusun kandidat trailing twelve months dari empat delta durasi yang tepat berurutan, konsisten secara emiten/konsep/unit/dimensi/scope/taxonomy, dan dapat melintasi batas tahun buku. Hasil tetap review-only dan runtime-ineligible. Panduan: [docs/XBRL_TTM_REVIEW.md](docs/XBRL_TTM_REVIEW.md).

### XBRL fundamental mapping preview

Setelah fakta XBRL, taxonomy, klasifikasi issuer, persetujuan filing, dan bukti mapping direview, buat preview metrik kanonis yang hanya untuk review:

~~~powershell
.\.venv\Scripts\python.exe -m scripts.xbrl.preview_xbrl_fundamentals .\data\parsed-instance.json .\data\mapping-registry.json .\data\taxonomy-catalog.json .\config\fundamental_metric_dictionary.json .\config\xbrl_sector_accounting_review_policy.json .\data\issuer-classifications.json .\data\filing-approvals.json --output .\data\fundamental-mapping-preview.json
~~~

Preview mewajibkan klasifikasi issuer dan filing yang disetujui, taxonomy fingerprint/QName persis, izin kamus metrik, report scope, period basis, unit persis, dan allowlist dimensi. Tool tidak menulis stock_fundamental; semua kandidat tetap needs_human_review dan runtime_eligible=false. Lihat docs/XBRL_FUNDAMENTAL_MAPPING_PREVIEW.md.

### Fundamental calculation engine (review only)

`scripts.research.calculate_fundamental_metrics` menghitung kandidat ROE berbasis rata-rata ekuitas awal/akhir periode, DER generik dengan pembatasan sektor, growth periode berdurasi yang bersebelahan, PER, dan PBV dari observasi approved. Semua hasil tetap `needs_human_review` dan `runtime_eligible=false`; tidak ada database/provider access. Panduan: [docs/FUNDAMENTAL_CALCULATION_ENGINE.md](docs/FUNDAMENTAL_CALCULATION_ENGINE.md).

### Unified stock scoring (review only)

`scripts.research.unified_stock_scoring` menggabungkan domain score fundamental, technical, valuation, dan risk dengan bobot/threshold policy yang disetujui per sektor. Tidak ada bobot atau threshold default yang ditebak. Skor risk wajib, coverage ditampilkan, dan risk veto dapat menahan kandidat BUY/HOLD. Semua label tetap review-only dan runtime-ineligible. Panduan: [docs/UNIFIED_STOCK_SCORING.md](docs/UNIFIED_STOCK_SCORING.md).

### News intelligence review (offline)

`scripts.research.review_news_intelligence` memeriksa source/domain allowlist, deduplikasi, exact issuer aliases, kategori event, dan keyword sentiment yang explainable. Semua hasil tetap review-only; script tidak mengambil berita atau membuat trading signal. Panduan: [docs/NEWS_INTELLIGENCE_REVIEW.md](docs/NEWS_INTELLIGENCE_REVIEW.md).

### IHSG & market intelligence (review only)

`scripts.research.review_market_intelligence` menghitung benchmark SMA20/SMA50, return dan volatilitas, regime candidate, market/sector breadth, volume, serta traded value dari snapshot lokal yang sudah memiliki provenance. Tidak ada provider fetch atau database writes; hasil tetap review-only. Panduan: [docs/IHSG_MARKET_INTELLIGENCE_REVIEW.md](docs/IHSG_MARKET_INTELLIGENCE_REVIEW.md).

### Portfolio intelligence (snapshot)

`GET /api/v1/portfolios/{portfolio_id}/analytics?source=...` menggabungkan ledger portofolio dan satu sumber harga untuk menghitung equity, realized/unrealized P&L, return atas modal bersih, serta konsentrasi posisi. Data yang hilang tidak diisi nol. Dividen dapat dicatat manual; sector allocation memakai klasifikasi IDX-IC yang disetujui reviewer. Historical performance dan risk tersedia melalui endpoint terpisah. Panduan: [docs/PORTFOLIO_INTELLIGENCE.md](docs/PORTFOLIO_INTELLIGENCE.md).

Endpoint `GET /api/v1/portfolios/{portfolio_id}/performance?source=...` merekonstruksi histori equity, TWR, volatilitas, dan drawdown dari ledger serta harga harian; metrik agregat ditahan jika coverage harga tidak lengkap. Lihat [docs/PORTFOLIO_INTELLIGENCE.md](docs/PORTFOLIO_INTELLIGENCE.md).

Endpoint `GET /api/v1/portfolios/{portfolio_id}/risk?source=...` menambahkan historical VaR, expected shortfall, volatilitas, dan korelasi antarposisi dengan coverage minimum 60 sesi. Lihat [docs/PORTFOLIO_INTELLIGENCE.md](docs/PORTFOLIO_INTELLIGENCE.md).

### ML & backtesting research

The existing SMA point-in-time backtest now reports expanded risk/performance metrics and a buy-and-hold reference. Logistic research training uses a purged time holdout plus expanding-window walk-forward evaluation. All outputs remain research-only. See [docs/ML_BACKTESTING.md](docs/ML_BACKTESTING.md).

Model registry mendukung preview probabilitas logistic baseline yang belum dikalibrasi melalui endpoint research-only. Preview memeriksa training cutoff, timestamp ketersediaan data, feature version, dan artifact SHA-256; tidak menghasilkan sinyal transaksi. Lihat [docs/ML_BACKTESTING.md](docs/ML_BACKTESTING.md).

Backtest mendukung SMA 5/20 crossover, EMA 9/21 crossover, dan RSI 14 mean-reversion (long/cash) dengan versi strategi tercatat. Lihat [docs/ML_BACKTESTING.md](docs/ML_BACKTESTING.md).


Portfolio Intelligence mendukung pencatatan dividen tunai manual dan sector allocation dari klasifikasi IDX-IC yang disetujui reviewer. Registry sektor tidak diisi otomatis; simbol tanpa evidence approved tetap unclassified. Migrasi 024–025 ditambahkan tetapi belum dijalankan. Lihat [docs/PORTFOLIO_INTELLIGENCE.md](docs/PORTFOLIO_INTELLIGENCE.md).


## Kebijakan sumber aktif (28 November 2026)

Saham hanya menggunakan impor BEI EOD. API.co.id dihentikan; Yahoo/yfinance hanya untuk IHSG `^JKSE`. Contoh sinkronisasi saham provider pada bagian lama dokumen merupakan jalur yang sudah dinonaktifkan. Database lokal telah menerapkan revision `035_bei_source_policy`; periksa revision aktual sebelum migrasi pada instalasi lain. Backup dan cleanup terpilih diperlukan sebelum 035, bukan penghapusan seluruh database. Screener BEI tersedia tanpa data provider tambahan; rumus dan kontrak pada `docs/bei-eod-summary.md`. Engine backtest lama belum disesuaikan dan form simulasi baru ditunda; riwayat dan ledger tetap dipertahankan.


Pada form Latihan Trading, persentase diisi sebagai persen (1 berarti 1%), bukan fraksi API. Jumlah transaksi diisi dalam lot dan dikonversi mengikuti saham per lot akun. Saldo dan harga menerima desimal titik/koma tanpa pemisah ribuan. Pengaturan lanjutan tersedia saat membuat akun; nilainya belum dapat diubah sesudah akun dibuat. Kalkulator Risiko tetap memakai menu /risk.


Market Intelligence BEI kini menyimpan satu hasil terbaru per saham/sumber pada market_signal_current (migrasi 036). Tombol Hitung analisis BEI memperbarui hasil maksimal sekali per hari WIB; Perbarui hanya membaca hasil. Histori harga tetap disimpan untuk indikator. Tabel market_signal lama dipertahankan sebagai arsip; snapshot BEI harian baru tidak ditambahkan ke sana. Menu memakai query latest=true; parameter tanggal pada API lama tetap didukung untuk arsip. Database lokal telah mencapai revision 036_current_market_signal.


Database lokal kini mencapai revision 037_shared_bei_history. View biasa bei_price_history memusatkan pembacaan histori BEI tanpa menyalin data; query terparameter bersama berada di app/modules/market/bei_queries.py. Constraint unik saham/tanggal/sumber mencegah duplikasi. Histori harga tetap relational, hasil analisis BEI tetap satu baris terkini per saham/sumber, dan API mengirim JSON sesuai filter. Audit storage pada docs/DB_STORAGE_AUDIT_2026-11-29.json; tidak ada penghapusan histori atau data pengguna pada perubahan ini.


Formula query pasar bersama diperluas melalui migration `039_shared_formulas`: histori/tanggal BEI, Screener, universe, coverage dan breadth memakai executor yang sama dengan sinyal. Sepuluh kontrak tetap ada di `app/db/formula_contracts.py`; SQL runtime dibaca dari tabel `formula`. Cakupan dan batas hasil: [docs/FORMULA.md](docs/FORMULA.md). Catatan revision sebelumnya di atas adalah riwayat penerapan; status database aktual perlu diperiksa pada lingkungan tujuan.


Cleanup lokal terbaru: revision `040_remove_unused_xbrl` menghapus hanya dua tabel XBRL kosong yang tidak dipakai runtime setelah backup dan pemeriksaan dependensi. Database menjadi42 tabel; histori, sinyal, fundamental aktif dan ledger dipertahankan. Parser XBRL berbasis file tetap tersedia. Bukti dan rollback: [docs/DB_SIMPLIFICATION_PLAN_2026-11-29.md](docs/DB_SIMPLIFICATION_PLAN_2026-11-29.md).


Status database lokal terbaru: `041_unified_market_signal`,41 tabel. Current dan arsip sinyal disimpan bersama di `market_signal` dengan is_current serta unique index parsial. Seluruh2835 baris sinyal dipertahankan; `market_signal_current` sudah dihapus. SQL runtime tetap di tabel `formula` tersendiri. Catatan revision036-040 di atas adalah riwayat, bukan schema terkini.


Pengujian integrasi penggabungan sinyal (hanya schema backup pra-041, dengan
data sintetis):

```powershell
.\.venv\Scripts\python.exe -m scripts.database.run_signal_merge_tests --schema-backup data/backups/before_signal_merge_20261129T034813Z.dump
```

Runner membuat database acak `codex_signal_*_test`, memulihkan schema saja,
menanam fixture sintetis, menjalankan test migrasi/formula/upsert/concurrency,
lalu menghapus database sementara dalam finally. Memerlukan izin CREATEDB dan
pg_restore PostgreSQL15 lokal; tidak menyalin data personal atau mengubah `.env`.


Berita aktif29November2026: RSS CNBC Market/CNN Ekonomi (izin dikonfirmasi pengguna),200headline awal tersimpan. config/news_sources.json mengelola feed. Jalankan `.\.venv\Scripts\python.exe -m scripts.news.news_worker --once --skip-gdelt` untuk satu siklus RSS; tanpa --once menjadi worker15menit. Belum ada task background yang diaktifkan. GDELT pelengkap sedang gagal/terbatasHTTP429. Panduan dan bukti: docs/news-source-catalog.md dan docs/NEWS_INGESTION_2026-11-29.json. Sentimen/tagging judul bersifat heuristik, tidak menjadi pemicu order otomatis.


Pengelola dapat memakai tombol **Ambil berita terbaru** di menu Berita untuk sinkronisasi RSS manual (news.view + role.manage, Origin diperiksa). Maksimal satu percobaan per5menit seluruh aplikasi; bukan satu kali perhari. **Perbarui** hanya membaca berita tersimpan. Endpoint/prosedur: docs/news-source-catalog.md.


Berita kini disaring untuk konteks pasar melalui config/news_relevance.json. Promo retail tersisih saat penyimpanan dan saat membaca arsip, sebelum pagination. Migration terbaru042_news_relevance menambah2formula berita (total12), tanpa tabel baru; database tetap41tabel. Detail/batas heuristik: docs/news-source-catalog.md.


Kalender kini mendukung pengambilan otomatis RDG dari halaman resmiBI lewat tombol **Ambil jadwal terbaru** (pengelola), default sekali/jam global. Tidak memerlukanCSV untuk sumberBI ini. Migration043_calendar_automatic mendukung jadwaldate-only tanpa jam palsu;24hariRDG2026 sudah terisi. BPSbelumterhubung. Kontrakpresisiwaktu/operasi/rollback: [docs/CALENDAR_AUTOMATIC.md](docs/CALENDAR_AUTOMATIC.md). Database tetap41tabel,formula13definisi.

### Satu role per akun (044)

Setiap akun ditugaskan satu role; satu role dapat memiliki banyak permission. Endpoint PUT /api/v1/users/{id}/roles mempertahankan field roles berupa array, tetapi wajib tepat satu kode. Array kosong atau beberapa kode ditolak422. Tidak ada pewarisan role otomatis; atur seluruh hak akses yang dibutuhkan pada permission role tersebut. Bootstrap lokal mengganti role User dengan Super Admin. Migration044 menambah unique user_id pada cfg_user_role setelah operator menyelesaikan akun lama yang multi-role melalui administrasi. Migration tidak memilih/menghapus role lama otomatis. Downgrade hanya melepas batas unik.

### Audit Trail

Menu Audit Trail menggantikan nama Audit Akses. Request HTTP aplikasi, termasuk GET data, CRUD, impor/sinkronisasi, akses akun dan hasil gagal, dicatat server ke tabel role_audit yang sudah ada. Permission system.audit tetap wajib. Filter kategori/hasil/pencarian serta total opsional tersedia tanpa mengubah respons caller lama. Riwayat bisnis lama tetap dipertahankan. Lihat docs/AUDIT_TRAIL.md untuk cakupan, pengecualian dan batas pencatatan (termasuk cache browser, CLI/background serta kegagalan penyimpanan audit).

### Retensi Audit Trail90hari

Audit Trail(role_audit) disimpan90hari sesuai keputusanpengguna. Saatserveraktif, cleanupstartup dan tiap1jam menghapus catatanlebih90hari dalam batchterbatas, tanpa menghapus ledger/transaksi. Migration045 menambahindekstanggal/id. Cleanupdinonaktifkanotomatis pada environmenttest, tidakmenjalankantestdiDBaplikasi. Backup sebelumupgrade/cleanupawal; lihat docs/AUDIT_TRAIL.md untukcakupan, lock, ringkasanpenghapusan danbatasservermati/backlog.
