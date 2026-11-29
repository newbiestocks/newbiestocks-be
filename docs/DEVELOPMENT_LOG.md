# DEVELOPMENT_LOG

Catatan ini wajib diperbarui Codex setiap menyelesaikan pekerjaan yang
bermakna.

## Project baseline

-   Project: newbiestock
-   Specification version: 1.0.0
-   Status: Specification approved; implementation not started.
-   Date initialized: 2026-11-25

## Final decisions

-   Multi-user with RBAC.
-   Recommendation + Paper Trading only.
-   Free-first data providers; paid provider-ready architecture.
-   Hybrid ML: pretrained models + custom model training.
-   Vue 3 + Vite, FastAPI, PostgreSQL.
-   Asia/Jakarta timezone.

## Progress

  -----------------------------------------------------------------------
  Phase                   Status                  Notes
  ----------------------- ----------------------- -----------------------
  Specification           Complete                Final project blueprint
                                                  prepared

  Phase 1: Foundation     Not started             Repository and runtime
                                                  setup

  Phase 2: Market Data    Not started             Provider adapters and
                                                  ingestion

  Phase 3: Portfolio &    Not started             User-isolated portfolio
  Favorite                                        

  Phase 4: News           Not started             News ingestion and NLP
  Intelligence                                    

  Phase 5: AI & ML        Not started             Models and
                                                  recommendation engine

  Phase 6: Paper Trading  Not started             Simulation and
  & Backtesting                                   deterministic risk

  Phase 7: Notifications  Not started             In-app, Telegram,
                                                  WhatsApp

  Phase 8: Production     Not started             Security, performance,
  Readiness                                       deployment
  -----------------------------------------------------------------------

## Change log

### 2026-11-25 --- Konfigurasi lingkungan

-   Menambahkan template environment development, test, dan production
    serta aturan agar file konfigurasi lokal tidak masuk repository.
-   File ditambahkan: `.gitignore` dan tiga file `.env.*.example`;
    dokumentasi diperbarui di `README.md` dan `DEPLOYMENT.md`.
-   Tidak ada migrasi database. Template diperiksa secara manual;
    pengujian runtime belum tersedia karena aplikasi belum dibuat.
-   Berikutnya: implementasi pemilihan dan validasi environment pada
    Phase 1, termasuk perlindungan database test.

### 2026-11-25 --- Nama aplikasi

-   Nama aplikasi ditetapkan sebagai **newbiestock**.
-   File diperbarui: `README.md`, `PROJECT_CONTEXT.md`, dan
    `DEVELOPMENT_LOG.md`.
-   Tidak ada perubahan kode atau migrasi database. Pengujian aplikasi
    belum tersedia; perubahan dokumentasi diperiksa secara manual.
-   Tahap berikutnya: Phase 1, fondasi repository dan runtime.

### 2026-11-25 --- Specification baseline

-   Confirmed multi-user with role and permission.
-   Confirmed recommendation and paper trading; no real-money execution.
-   Confirmed free-first provider strategy, ready for paid providers
    later.
-   Confirmed hybrid pretrained + custom-trained ML strategy.
-   Consolidated product modules, frontend/backend architecture,
    database concepts, API baseline, ML governance, and deployment
    guidance.
-   No application code or database migrations have been implemented
    yet.

## Rules for future entries

For each update record: - Date. - Phase and task. - Summary of
changes. - Files added/modified/deleted. - Database migrations. - Tests
executed and results. - Known issues and decisions needed. - Next step.

Never mark a phase complete solely because files were generated; verify
runtime and tests.

## 2026-11-25 — Phase 1: fondasi awal

- Menambahkan backend FastAPI, validasi environment, pemeriksaan health/readiness PostgreSQL, kerangka Alembic, frontend Vue/Vite, dan template environment terpisah.
- Dependensi backend: FastAPI/Uvicorn untuk API, Pydantic Settings untuk konfigurasi, SQLAlchemy/psycopg untuk PostgreSQL, Alembic untuk migrasi, pytest/httpx untuk pengujian. Frontend memakai Vue, Router, Pinia, dan Vite sesuai arsitektur; semua membutuhkan instalasi lokal.
- Belum ada migrasi tabel, autentikasi, RBAC, atau fitur data pengguna. Database dan akun perlu dibuat oleh administrator secara terpisah. Guard nama database test hanya perlindungan tambahan, bukan isolasi akses.
- Phase 1 masih berlangsung: koneksi PostgreSQL nyata dan integrasi end-to-end perlu diverifikasi setelah kredensial dan server tersedia.
- Verifikasi: `python -m compileall -q backend\app backend\tests backend\migrations` berhasil. Instalasi pip gagal karena akses jaringan dibatasi; instalasi npm dihentikan setelah tidak mendapat respons. Karena dependensi belum tersedia, pytest, build frontend, dan pemeriksaan runtime belum dijalankan. PostgreSQL client tersedia, tetapi koneksi server belum diverifikasi.
- Instalasi dependensi backend dan frontend kini terdeteksi; pytest: 5 lulus dan build Vite berhasil. Skrip `scripts/setup_env.py` ditambahkan untuk memasukkan password database secara lokal dan membuat kunci acak. Koneksi PostgreSQL masih menunggu konfigurasi lokal.
- Database development dan test terhubung dengan akun masing-masing; Alembic upgrade dijalankan (belum ada revisi aplikasi). Endpoint health/readiness dan proxy frontend mengembalikan HTTP 200. Port backend lokal diubah menjadi 8011 karena port 8000 sudah dipakai proses lain; frontend berjalan pada 5173.

## 2026-11-25 — Identitas dan sesi awal

- Menambahkan migrasi akun, sesi, dan batas percobaan login; endpoint login/me/logout, pembuatan akun melalui CLI, form login, dan konfirmasi logout menggunakan SweetAlert2 11.26.25 (dependency UI tambahan untuk dialog konfirmasi konsisten).
- Migrasi diterapkan ke database test dan development. Tes pada database test: 6 lulus; build frontend berhasil. Pemeriksaan server aktif: readiness 200 dan /auth/me tanpa sesi 401.
- Akun pertama harus dibuat secara interaktif oleh pengguna. RBAC, administrasi akun, manajemen sesi, audit, password reset, dan hardening produksi belum tersedia. Data pengguna lain belum diimplementasikan.

## 2026-11-25 — Pendaftaran akun

- Menambahkan endpoint pendaftaran dan form daftar dengan konfirmasi SweetAlert, validasi password, hash, pembatasan percobaan bersama login, dan pemeriksaan email duplikat. Akun belum memiliki verifikasi email atau role; tidak siap untuk pendaftaran publik produksi.
- Pengujian database test: 7 lulus; build frontend berhasil. Tidak ada migrasi baru.

## 2026-11-25 — Tata letak login dan dashboard

- Memindahkan form login/daftar ke `Login.vue` dengan konten pengantar tetap tersedia; halaman dashboard terpisah di `/`, dengan pengalihan ke `/login` jika belum ada sesi. Konfirmasi logout tetap memakai SweetAlert.
- Layout desktop menyusun pengantar di kiri dan form di kanan; layar sempit memakai susunan vertikal ringkas. Build frontend berhasil. Pemeriksaan visual interaktif dan ukuran viewport ekstrem belum dilakukan; pada layar terlalu pendek konten dapat bergulir agar tetap bisa diakses.

## 2026-11-25 — Saran password browser

- Menonaktifkan permintaan autocomplete pada form akun dan input login/daftar. Browser atau pengelola password tetap dapat mengabaikan pengaturan ini. Build frontend berhasil.

## 2026-11-25 — Panjang password

- Menyesuaikan minimum password pendaftaran dan pembuatan akun CLI menjadi 8 karakter, termasuk validasi form dan backend.
- Verifikasi: validasi backend menerima 8 karakter dan menolak 7 karakter; build frontend berhasil.

## 2026-11-25 — Satu file environment

- Menggabungkan konfigurasi ke `.env` dengan `APP_ENV` dan prefix per environment, mempertahankan database dan credential terpisah. File konfigurasi lama disimpan sebagai cadangan dan tidak lagi dibaca; template baru `.env.example` dan skrip setup diperbarui.
- Pengujian konfigurasi: 6 lulus; koneksi database development dan test terverifikasi dengan akun masing-masing. Tidak ada migrasi database.

## 2026-11-25 — Struktur mengikuti referensi FDS dan nama baru

- Mengganti nama aplikasi menjadi newbiestocks dan tanda logo menjadi N. Backend dipisah menjadi `core`, `db`, dan `modules/auth` (route, schema, service, repository); frontend dipisah menjadi pages, komponen autentikasi, services, shared, dan styles. Folder backend diubah menjadi `newbiestocks-be`.
- Akun dan database yang ada tetap digunakan. Migrasi skema tidak diperlukan. Pengujian backend test: 8 lulus; build frontend berhasil. Endpoint health dan readiness aktif.
- Folder frontend masih bernama `frontend` karena sedang terkunci proses Windows; penamaan `newbiestocks-fe` menunggu folder tersebut dilepas.

## 2026-11-25 — Nama folder frontend

- Mengganti nama folder `frontend` menjadi `newbiestocks-fe`, dan memperbarui petunjuk penggunaan serta arsitektur. Tidak ada perubahan database.

## 2026-11-25 — Lokasi konfigurasi backend

- Memindahkan `.env` dan `.env.example` ke `newbiestocks-be`, serta memperbarui pembaca konfigurasi dan skrip setup tanpa mengubah kredensial.

## 2026-11-25 — Penataan folder proyek dan log

- Root hanya berisi folder backend, frontend, dan referensi. Virtual environment, konfigurasi, dan dokumentasi dipindahkan ke backend; konfigurasi lama tetap disimpan sebagai cadangan. Cache frontend dan log dikelompokkan dalam folder aplikasi masing-masing.
- Tes backend: 8 lulus; build frontend berhasil setelah pemindahan. Tidak ada perubahan database.

## 2026-11-25 — Merapikan dokumen backend

- Menghapus empat dokumen backend yang identik dengan folder referensi. Dokumen operasional dan development log yang berisi pembaruan proyek dipindahkan ke `docs/`; `README.md` dan aturan `AGENTS.md` tetap di root backend.
- Tidak ada perubahan kode aplikasi atau database; kesamaan empat file dikonfirmasi dengan hash sebelum dihapus.

## 2026-11-25 — Role dan daftar pantauan pribadi

- Menambahkan migrasi `002_rbac` (empat role, permission granular, role User untuk akun lama dan baru) dan `003_favorites` (daftar pantauan berdasarkan user serta permission). Endpoint profil memeriksa `account.view`; seluruh query favorit terikat identitas sesi dan memeriksa `favorite.manage`.
- Dashboard menampilkan akun dan role serta formulir daftar pantauan dengan status kosong, error, izin ditolak, pagination, dan konfirmasi SweetAlert saat menghapus. Data pasar, validasi emiten, administrasi role, portfolio, dan modul roadmap lainnya belum tersedia.
- Verifikasi akhir tahap ini: migrasi diterapkan di database test dan development; 9 tes backend lulus termasuk penolakan akses tanpa izin dan isolasi dua akun, build frontend berhasil, readiness HTTP 200, dan endpoint favorites tanpa sesi mengembalikan 401. Tampilan belum diuji secara visual di semua perangkat.

## 2026-11-25 — Data penutupan historis

- Menambahkan migrasi `004_market`, permission `market.view`, endpoint overview yang menampilkan penutupan terakhir per simbol dan sumber, serta impor CSV lokal yang validasi dan tidak menimpa data lama. Simpan provenance sumber, waktu sumber, waktu impor, serta status historical; dashboard menyediakan status kosong/error/izin ditolak dan pagination.
- Yahoo/yfinance belum diaktifkan: dokumentasi yfinance menyatakan data Yahoo untuk penggunaan pribadi dan hak penggunaan perlu diperiksa; aplikasi multi-user memerlukan sumber yang sesuai lisensi. Tidak ada permintaan data otomatis dan tidak ada harga contoh yang dimasukkan.
- Migrasi test dan development berhasil, 10 tes backend lulus termasuk impor ulang dan permission; build frontend berhasil. Pengujian visual pada semua ukuran perangkat belum dilakukan.

## 2026-11-25 — Sidebar, tema, dan fondasi portofolio manual

- Menambahkan sidebar responsif dengan mode ringkas, header nama akun dan pilihan tema, serta ikon notifikasi yang dinonaktifkan karena backend notifikasi belum tersedia. Pola layout merujuk FDS; tidak ada klaim notifikasi aktif.
- Migrasi `005_portfolio` menambahkan portofolio, posisi, transaksi, dan permission. Transaksi manual memakai Decimal, weighted average cost, fee, penguncian, dan request ID idempoten; seluruh query dibatasi user yang login. Tidak ada integrasi broker.
- Migrasi diterapkan pada database test dan development; 11 tes backend lulus, termasuk rekonsiliasi sederhana, batas nilai, idempotensi, dan isolasi dua pengguna. Build frontend berhasil. Uji visual browser dan seluruh perangkat belum dilakukan. Fitur kas masuk/keluar, reversal, corporate action, harga otomatis, dan modul produk lainnya masih belum selesai.

## 2026-11-25 — Notifikasi transaksi dalam aplikasi

- Migrasi `006_notifications` menambahkan riwayat, unread count, permission dan pembatasan per pemilik. Transaksi portofolio dan notifikasi dicatat secara atomik; retry idempoten tidak menggandakan notifikasi. Header menampilkan daftar dan penanda dibaca, dengan polling 30 detik pada halaman aktif.
- Migrasi diterapkan pada test dan development; 11 tes lulus termasuk isolasi, unread, CSRF, dan idempotensi; build frontend berhasil. Belum ada WebSocket, channel eksternal atau pengujian visual perangkat.

## 2026-11-25 — Kalkulator risiko deterministik

- Migrasi `007_risk` menambahkan permission; endpoint dan halaman kalkulator long menghitung batas risiko, kas, alokasi, dan likuiditas dari masukan eksplisit dengan Decimal, fee dan slippage. Hasil menyebutkan faktor pembatas dan keterbatasan; tidak membuat order atau memakai ML.
- Migrasi test/development berhasil; 12 tes backend lulus, termasuk batas kas nol, stop tidak valid, contoh perhitungan, dan authorization. Build frontend berhasil; pengujian visual perangkat belum dilakukan. Kalkulator belum menghitung paparan portofolio atau konsentrasi sektor.

## 2026-11-25 — Keamanan akun dan mutasi kas

- Menambah perubahan sandi dengan verifikasi sandi lama, pembatasan percobaan, dan pencabutan sesi lain dalam satu transaksi. Login dan perubahan sandi mengunci akun yang sama untuk mencegah sesi lama tercipta setelah pencabutan.
- Migrasi `008_cash` menambah setoran dan penarikan manual dengan histori, saldo terkunci, idempotensi, isolasi pemilik, dan notifikasi. Tidak ada transfer dana sungguhan.
- Migrasi test dan development berhasil; 13 tes backend lulus, termasuk perubahan sandi/sesi, kas, idempotensi dan isolasi; build frontend berhasil. Uji visual dan pengujian race yang berjalan paralel belum dilakukan.

## 2026-11-25 — Penelusuran saham historis

- Menambahkan endpoint simbol dan riwayat harga dengan filter tanggal/sumber, pagination, permission dan timestamp sumber/impor. Menu Data Saham menampilkan data yang diimpor, label historis dan status kosong; tidak mengklaim daftar simbol sebagai master emiten.
- 13 tes backend lulus, termasuk filter riwayat dan penolakan akses; build frontend berhasil. Tidak ada migrasi. Pengujian visual perangkat belum dilakukan.

## 2026-11-25 — Indikator historis dasar

- Menambahkan perhitungan SMA 5/20/50 dari satu sumber berdasarkan penutupan terakhir yang tersimpan, provenance dan keadaan data tidak cukup, serta tombol SMA pada halaman Data Saham. Bukan sinyal atau rekomendasi; perhitungan menggunakan histori terbaru dan belum point-in-time untuk backtest.
- Tidak ada migrasi; 13 tes backend lulus, termasuk SMA dengan data cukup dan tidak cukup, filter dan permission; build frontend berhasil. Uji visual multi-perangkat belum dilakukan.

## 2026-11-25 — Indikator penutupan lanjutan

- Memperluas perhitungan satu sumber menjadi SMA 5/20/50/200, EMA 9/21/50, RSI 14 Wilder dan MACD 12/26/9 dari maksimal 250 observasi. EMA dimulai dari SMA periode awal, RSI datar ditetapkan 50. Tidak ada sinyal atau klaim probabilitas; nilai yang belum cukup data tetap kosong.
- Tidak ada migrasi; 14 tes backend lulus, termasuk input datar, data tidak cukup dan permission; build frontend berhasil. Perhitungan belum point-in-time untuk backtest; uji visual perangkat belum dilakukan.

## 2026-11-25 — Paper trading manual

- Migrasi `009_paper` menambah akun, posisi, order, dan permission simulasi terpisah. Fill memakai harga input manual, fee/slippage dan pemeriksaan deterministik (`risk/engine.py`) untuk lot, likuiditas input, kas, jumlah posisi, alokasi dan risiko. Stop hanya estimasi; tidak ada koneksi broker, data realtime atau eksekusi stop otomatis. UI dan dokumentasi menyebutkan keterbatasan serta metode book equity.
- Migrasi pada database test dan development berhasil; 16 tes backend lulus, mencakup isolasi pengguna, batas risiko, fee/slippage, idempotensi dan order. Build frontend berhasil. Uji visual, pengujian race paralel, dan fitur paper trading yang belum ada dijelaskan di README.

## 2026-11-25 — Valuasi portofolio historis

- Menambahkan valuasi per posisi berdasarkan sumber historis yang dipilih, waktu sumber/impor, nilai dan P/L belum terealisasi. Total hanya dihitung jika seluruh posisi memiliki harga. Pembacaan memakai snapshot database konsisten dan permission market/portfolio; harga dan emiten belum diverifikasi, dan belum termasuk fee jual.
- 17 tes backend lulus, termasuk nilai parsial/lengkap, pemilik, dan dua order paper bersamaan pada batas satu posisi. Build frontend berhasil; belum ada uji visual multi-perangkat.

## 2026-11-25 — Berita GDELT

- Migrasi `010_news` menambah metadata berita, status sinkronisasi dan permission. Adapter GDELT DOC terpisah menggunakan timeout, batas payload, validasi URL, rate limit 30 detik bersama dan deduplikasi; gagal tidak menghapus data. Hanya judul dan link disimpan. UI mencantumkan atribusi GDELT dan membedakan waktu terindeks dari publikasi.
- 19 tes backend lulus, termasuk adapter transport mock dan permission/cache; build frontend berhasil. Percobaan koneksi asli dari lingkungan ini gagal (`ConnectError`), sehingga integrasi jaringan nyata belum terverifikasi. Sinkronisasi belum dijadwalkan otomatis; sentiment dan pemetaan saham belum tersedia. Sumber ketentuan: https://www.gdeltproject.org/about.html#termsofuse dan https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/.

## 2026-11-25 — Administrasi pengguna dan permission

- Migrasi `011_admin` menambah `user.view`, `role.manage`, dan audit perubahan role/permission. Backend memvalidasi ulang sesi dan permission di dalam transaksi yang diserialisasi, mencegah penghapusan Super Admin aktif terakhir serta permission dasar Super Admin. UI dibatasi role tetapi bukan kontrol keamanan.
- Bootstrap Super Admin pertama tersedia melalui terminal dengan verifikasi sandi dan hanya jika belum ada Super Admin aktif; tidak ada akun yang dipromosikan secara otomatis. Manajemen pengguna belum mencakup pembuatan/deaktivasi akun atau tampilan audit.
- Migrasi test/development berhasil; 21 tes backend lulus termasuk bootstrap, privilege denial, audit dan guard; build frontend berhasil. Uji visual perangkat dan integrasi penuh browser belum dilakukan.

## 2026-11-25 — Worker berita terpisah

- Memisahkan `sync_once` dan menambahkan worker opsional dengan interval minimal lima menit. Worker tidak berjalan secara otomatis dan tidak memanggil provider dari request halaman; gagal sinkronisasi tidak menghapus data tersimpan.
- Koneksi GDELT asli tetap belum terverifikasi karena koneksi keluar dari lingkungan ini ditolak; worker belum diaktifkan.

## 2026-11-25 — Backtest SMA point-in-time terbatas

- Migrasi `012_backtest` menambah hasil pribadi, izin dan request idempoten. Strategi SMA 5/20 menggunakan data yang sudah tersedia sebelum hari eksekusi, batas risk engine, fee/slippage dan lot; hasil mencantumkan asumsi, hash dataset, kualitas ketersediaan serta equity curve. Hasil tidak lengkap tidak menampilkan metrik total. Penutupan dan stop hanyalah fill hipotetis, bukan jaminan.
- Migrasi test/development berhasil; 24 tes backend lulus termasuk look-ahead, gap, idempotensi dan isolasi; build frontend berhasil. Data historis yang baru diimpor tidak otomatis memenuhi point-in-time. Grafik SVG dipakai sementara karena paket TradingView belum terpasang; uji visual browser terhalang penolakan otomatis sandbox.

## 2026-11-25 — Status akun dan tampilan audit

- Migrasi `013_admin_status` menambah permission perubahan status dan pembacaan audit untuk Super Admin. Penonaktifan mencabut sesi akun dalam transaksi yang diaudit; Super Admin aktif terakhir dilindungi. UI konfirmasi status dan halaman audit tetap memeriksa permission di backend.
- Migrasi test/development berhasil; 24 tes backend lulus termasuk akses ditolak, pencabutan sesi dan audit status; build frontend berhasil. Bootstrap admin pertama masih perlu dijalankan secara lokal oleh pemilik akun; belum ada pembuatan pengguna oleh administrator.

## 2026-11-25 — WebSocket notifikasi

- Menambahkan WebSocket dengan pemeriksaan origin, sesi, permission, batas 50 koneksi per proses, dan pemeriksaan perubahan tiap sekitar 10 detik. Payload hanya sinyal; frontend memulihkan notifikasi melalui REST setelah reconnect dan fallback berkala. Sesi yang dicabut ditolak pada pemeriksaan berikutnya.
- 25 tes backend lulus termasuk origin serta pencabutan sesi WebSocket; build frontend berhasil. Proxy Vite diuji menolak WebSocket tanpa sesi. Browser UI otomatis masih terhalang peninjau izin sandbox; load test dan reverse proxy production belum diuji.

## 2026-11-25 — Screener dan kalender historis

- Menambahkan filter RSI 14 dan hubungan SMA 5/20 dari satu sumber, dibatasi 25 simbol per batch dengan status data tidak cukup. Ini bukan sinyal atau rekomendasi. Menambahkan migrasi `014_calendar`, impor CSV atomik dan kalender berizin dengan sumber, zona waktu serta timestamp impor.
- Migrasi test/development berhasil; 27 tes backend lulus termasuk filter, kalender, validasi zona waktu, isolasi permission dan impor atomik/duplikat. Build frontend berhasil; jadwal harus diperiksa pada sumber dan tidak disinkronisasi otomatis. Uji visual browser belum dilakukan.

## 2026-11-25 — Fundamental point-in-time

- Migrasi `015_fundamental` menambah observasi fundamental berversi dengan sumber, unit, waktu tersedia dan waktu impor. Impor CSV memvalidasi tipe, URL dan precision, atomik serta tidak menimpa versi lama; endpoint point-in-time hanya mengembalikan data yang telah tersedia dan diimpor pada waktu acuan. Halaman Fundamental menunjukkan provenance dan keadaan kosong.
- Migrasi test/development berhasil; 28 tes backend lulus termasuk koreksi versi, import atomik, duplikasi, waktu tersedia/impor, dan permission. Build frontend berhasil. Nilai belum diverifikasi atau diturunkan otomatis; UI visual belum diuji dalam browser.

## 2026-11-25 — Opt-in notifikasi per pengguna

- Migrasi `016_notification_settings` menambahkan pilihan in-app yang awalnya nonaktif serta audit perubahan. Peristiwa portofolio, kas dan paper hanya membuat notifikasi baru jika pemilik mengaktifkannya; riwayat lama tidak dihapus. UI pengaturan menggunakan konfirmasi dan permission backend.
- Migrasi test/development berhasil; 28 tes backend lulus termasuk opt-in, opt-out, audit dan isolasi pengguna; build frontend berhasil. Channel eksternal belum tersedia.

## 2026-11-25 — Registry dan baseline model riset; ikon Lucide

- Migrasi `017_model_registry` menambah registry model riset dan permission. Training logistik dijalankan terpisah dari web, menggunakan fitur point-in-time, target lima observasi, holdout kronologis dengan purge dan normalisasi train-only. Tidak ada model terlatih otomatis, kalibrasi, inference atau rekomendasi; metadata menyatakan status research.
- Sidebar, header, tema, logout dan bel notifikasi menggunakan `lucide-vue-next` yang telah dipasang pengguna. Memperbaiki sejumlah karakter pemisah tampilan yang sebelumnya rusak.
- Migrasi test/development berhasil; pengujian baseline dan CLI pada dataset test sintetis berhasil, build frontend berhasil. Pengujian visual browser terhalang penolakan otomatis sandbox; model pretrained, walk-forward, kalibrasi, dan sinyal belum tersedia.

## 2026-11-25 — Penyesuaian pilihan database

- Pengguna meminta satu database aplikasi bernama `newbie_stocks` dan tidak ingin database test. Nilai `TEST_DATABASE_URL` telah dikosongkan, sehingga test tidak diarahkan ke data aplikasi. Template dan skrip setup menggunakan nama database baru; tidak ada schema test yang dibuat dan tidak ada test dijalankan pada perubahan ini.
- Database aktif masih `newbiestock_dev`. Script `scripts/unify_database.py` disiapkan untuk rename dengan administrator PostgreSQL; penggantian belum dilakukan karena koneksi DBeaver masih aktif dan sandi administrator hanya bisa dimasukkan lokal.

## 2026-11-25 — Penyesuaian navigasi FDS

- Status sidebar ringkas disimpan di browser; popover notifikasi menutup saat klik di luar atau Escape dan mengembalikan fokus ke tombol. Tidak ada pengujian yang dijalankan atas permintaan pengguna.

## 2026-11-25 — Database aplikasi newbie_stocks

- Database development diganti dari `newbiestock_dev` menjadi `newbie_stocks` tanpa menghapus tabel. `DEVELOPMENT_DATABASE_URL` diperbarui dan `TEST_DATABASE_URL` dikosongkan sesuai permintaan; tidak membuat database/schema test baru.
- Backend dinyalakan kembali; koneksi menunjukkan database `newbie_stocks` dengan migrasi `017_model_registry`. Tidak menjalankan test atas permintaan pengguna.

## 2026-11-25 — Tandai semua notifikasi dibaca

- Menambahkan endpoint dan aksi konfirmasi untuk menandai seluruh notifikasi milik akun aktif sebagai dibaca. Tidak ada migrasi dan tidak menjalankan test atas permintaan pengguna; backend dinyalakan ulang.

## 2026-11-25 — Ringkasan status data

- Menambahkan status impor dan sinkronisasi pada dashboard dengan permission backend. Waktu impor tidak diklaim sebagai harga realtime. Tidak ada migrasi dan tidak menjalankan test/build atas permintaan pengguna; backend dinyalakan ulang.

## 2026-11-25 — Pengelolaan sesi

- Migrasi `018_sessions` menambah UUID acak pada sesi tanpa mengekspos token. Endpoint dan UI menampilkan serta mencabut hanya sesi pemilik dengan permission, origin dan konfirmasi; sesi saat ini menghapus cookie ketika dicabut.
- Migrasi diterapkan ke `newbie_stocks` dan backend dinyalakan ulang. Tidak menjalankan test atau build atas permintaan pengguna; pengelolaan sesi belum diverifikasi secara end-to-end.

## 2026-11-25 — Grafik historis per sumber

- Menambahkan grafik penutupan pada halaman Data Saham dengan memanfaatkan komponen grafik yang sama dengan backtest; grafik hanya memakai satu sumber yang dipilih dan halaman hasil aktif. Menambahkan peringatan mata uang/simbol pada backtest.
- Tidak ada migrasi; tidak menjalankan test atau build atas permintaan pengguna. Visualisasi browser belum diverifikasi.

## 2026-11-25 — Panduan pemeliharaan

- Menambahkan `docs/PANDUAN_KODE.md` untuk menjelaskan struktur, alur login/RBAC, database, sumber data, simulasi, risiko, model dan notifikasi. Tidak ada perubahan database atau pengujian.
- Memperbarui rujukan dokumen pada `newbiestocks-fe/AGENTS.md` agar menunjuk folder referensi dan development log yang benar.
- Konfigurasi production database juga dikosongkan agar tidak diam-diam menunjuk database lain atau data development; hanya database aplikasi `newbie_stocks` yang aktif pada konfigurasi lokal.

## 2026-11-25 — Tema per akun

- Migrasi `019_user_settings` menambah pilihan tema per pengguna, permission dan audit before/after. Header menggunakan pengaturan akun jika tersedia dan tetap memakai preferensi browser sebagai nilai awal. Perubahan memeriksa origin dan permission backend.
- Migrasi diterapkan ke `newbie_stocks` dan backend dinyalakan ulang. Tidak menjalankan test atau build atas permintaan pengguna; sinkronisasi tema lintas perangkat belum diverifikasi secara end-to-end.

## 2026-11-25 — Pembatalan transaksi dan mutasi kas portofolio (backend)

- Migrasi `020_portfolio_reversal`: kolom `reversal_of` dan `reversal_reason` pada `portfolio_transaction` dan `portfolio_cash_entry`, indeks unik parsial (satu entri hanya bisa dibatalkan sekali), serta tabel `portfolio_audit` (before/after, alasan, pelaku). Downgrade ditolak jika sudah ada entri pembalik.
- Baris asli tidak pernah diubah atau dihapus. Pembatalan membuat entri pembalik (BUY menjadi SELL, SELL menjadi BUY, setoran menjadi penarikan dan sebaliknya) dengan harga, jumlah, dan fee yang sama; `realized_pnl` pembalik adalah negasi aslinya.
- Aturan transaksi saham: hanya transaksi efektif terbaru per simbol yang boleh dibatalkan (urutan LIFO), supaya posisi, biaya rata-rata, dan kas kembali persis. Pembatalan penjualan ditolak bila kas tidak cukup; pembatalan setoran ditolak bila membuat kas negatif. Entri pembalik tidak bisa dibatalkan lagi.
- Endpoint baru: `POST /portfolios/{id}/transactions/{tid}/reversal`, `POST /portfolios/{id}/cash-entries/{eid}/reversal` (permission `portfolio.manage`, cek origin, `request_id` untuk idempotensi, alasan wajib) dan `GET /portfolios/{id}/audit` (`portfolio.view`). Respons daftar transaksi dan kas menambah `reversal_of`, `reversal_reason`, `reversed_by`, `reversible`; field lama tidak berubah. Valuasi tidak diubah karena membaca posisi dan kas yang sudah dikoreksi.
- Tanpa permission baru. Migrasi belum diterapkan ke `newbie_stocks`. Tidak menjalankan test atau build atas permintaan pengguna; hanya pemeriksaan sintaks Python. Frontend belum dikerjakan.

## 2026-11-25 — Frontend pembatalan portofolio dan dashboard bergrafik

- Halaman Portofolio: kolom Status dan Aksi pada riwayat transaksi dan mutasi kas; tombol Batalkan (ikon Lucide Undo2) membuka SweetAlert dengan alasan wajib, memakai satu `request_id` per percobaan. Entri yang sudah dibatalkan diberi label, entri pembalik menampilkan rujukan, dan panel "Jejak pembatalan" membaca `GET /portfolios/{id}/audit`. Tombol aktif sesuai field `reversible` dari backend; aturan akhir tetap diperiksa server.
- Dashboard: komponen baru `PortfolioSummary` (kartu Kas, biaya perolehan posisi, jumlah posisi, dan diagram komposisi) dan `BarChart` yang dapat dipakai ulang. Komposisi memakai biaya perolehan dari catatan manual, bukan nilai pasar. Total dijumlah dalam sen (BigInt). Header dirapikan; grafik harga, tabel pasar, status data, dan pantauan tetap dipakai ulang. Tanpa dependensi baru; warna lewat token tema.
- Tidak menjalankan test atau build atas permintaan pengguna; hanya pemeriksaan sintaks script dan keseimbangan tag. Tampilan browser, mode gelap, dan responsif belum diverifikasi visual.


## 2026-11-25 — Hardening pembatasan autentikasi dan sinkronisasi dokumentasi

- Pembatasan percobaan registrasi/login menghitung dua dimensi: alamat klien dan identitas email yang dinormalisasi. Batas tetap 10 percobaan per 15 menit untuk masing-masing dimensi; nilai IP/email tidak disimpan mentah, dan kuncinya disamarkan dengan HMAC-SHA256 berbasis `APP_SECRET_KEY` agar tidak mudah ditebak offline. Header forwarded tidak dipercaya otomatis sebelum reverse proxy tepercaya dikonfigurasi.
- README diperbarui agar menjelaskan rate limit, status migrasi reversal 020_portfolio_reversal yang belum diterapkan ke database lokal, dan penundaan test sesuai keputusan pengguna.
- Kunci rate limit sekarang menggunakan HMAC-SHA256 dengan `APP_SECRET_KEY`; pesan validasi query GDELT diperbaiki agar rentang 2–200 karakter tampil benar.
- Tidak menjalankan test, build, migrasi, atau mengakses database aktif sesuai instruksi pengguna. Perubahan perlu pemeriksaan manual setelah diambil; migrasi 020 tetap menunggu backup dan persetujuan eksplisit.


## 2026-11-25 — Perbaikan penghitung kegagalan login

- Memisahkan pemeriksaan batas dari pencatatan percobaan. Pemeriksaan hanya membaca jumlah dalam jendela 15 menit; hitungan bertambah setelah login gagal (HTTP 401), permintaan pendaftaran (termasuk duplikat), atau verifikasi sandi saat ganti sandi gagal. Login sukses tidak menghabiskan kuota.
- File diubah: `app/modules/auth/service.py`, `app/modules/auth/repository.py`, `app/modules/auth/route.py`, dan `README.md`. Identitas klien dan email tetap disimpan sebagai HMAC, bukan nilai mentah.
- Tidak ada migrasi database. Tidak menjalankan test, build, lint, atau migrasi sesuai keputusan saat ini; verifikasi dilakukan melalui pemeriksaan perubahan source saja.
- Risiko tersisa: pencatatan memakai jendela tetap 15 menit sejak percobaan pertama, bukan sliding window. Kebijakan lockout berbasis identitas juga perlu dipantau agar tidak menjadi sarana mengganggu login akun tertentu.


## 2026-11-25 — Stock Screener lima strategi dan snapshot indikator

- Backend Screener diperluas menjadi Trend Following, Momentum, Breakout, Volume Spike, dan Custom Screener. Filter membaca snapshot per simbol/sumber dari tabel `market_indicator`; tidak menghitung ulang histori pada setiap request. Batch tetap dibatasi 25 simbol dan endpoint memeriksa sesi, permission `market.view`, serta origin.
- Migrasi `021_market_screener` menambahkan kolom OHLCV opsional pada `market_close` dan tabel snapshot indikator. Dependensi migrasi adalah `020_portfolio_reversal`; keduanya belum dijalankan ke database aktif. Setelah migrasi, impor OHLCV memperbarui snapshot; `refresh_market_indicators.py` membangun ulang snapshot untuk histori yang sudah ada.
- Breakout memerlukan high 20 sesi sebelumnya; Volume Spike memerlukan volume sesi terakhir dan 20 sesi sebelumnya. CSV close-only tetap dapat diimpor, tetapi dua strategi tersebut tidak akan menghasilkan kecocokan tanpa data OHLCV yang diperlukan. Data tidak cukup tidak diperlakukan sebagai sinyal.
- Frontend menyediakan lima preset, filter custom, tabel hasil dengan provenance, loading/error/permission states, dan pagination.
- Tidak menjalankan test, build, lint, migrasi, atau mengakses database aktif sesuai keputusan pengguna. Perlu pemeriksaan source lanjutan dan verifikasi manual setelah pemilik menerapkan migrasi serta mengimpor OHLCV berlisensi.


## 2026-11-25 — Adapter OHLCV Api.co.id (implementasi awal)

- Menambahkan konfigurasi provider development-only melalui `DEVELOPMENT_IDX_API_BASE_URL` dan `DEVELOPMENT_IDX_API_KEY`, adapter HTTP untuk endpoint Daily, serta CLI `sync_market.py` untuk sinkronisasi ticker yang dipilih secara eksplisit.
- Bar OHLCV divalidasi dan di-upsert ke `market_close`; snapshot indikator diperbarui dalam transaksi yang sama. Default satu halaman per simbol untuk menjaga kuota; halaman cursor tambahan harus diminta secara eksplisit.
- Dokumentasi mencatat 500 hit sukses/bulan pada Free, 30 request/menit, satu request minimal per simbol, provenance timestamp, serta batasan bahwa data disalurkan pihak ketiga dan bukan data resmi BEI.
- File: `app/core/config.py`, `app/modules/market/providers/api_co_id.py`, `app/modules/market/providers/__init__.py`, `sync_market.py`, `.env.example`, `README.md`.
- Tidak ada migrasi database. Tidak ada test, lint, build, atau request provider yang dijalankan. API key pengguna tidak dapat dibaca dari environment lokal melalui GitHub.
- Berikutnya: setelah perubahan masuk ke working copy lokal, verifikasi konfigurasi tanpa menampilkan key dan jalankan sinkronisasi satu ticker (BBCA) dengan satu halaman; periksa hasil bar dan snapshot sebelum memperluas daftar simbol.


## 2026-11-25 — Market scheduler dan freshness

- Menambahkan worker terpisah `market_data_worker.py` untuk ticker eksplisit, interval minimum 60 menit (default 24 jam), maksimum 50 ticker, dan satu halaman default per ticker.
- Worker mencatat status `api.co.id` pada tabel `provider_sync` yang sudah ada; tidak menambah migrasi.
- Menambahkan `GET /api/v1/market/data-status` yang dilindungi permission market.view, menampilkan candle terakhir dan status fresh/stale tanpa memanggil provider.
- Ambang freshness default lima hari kalender; dapat diatur 1–30 hari.
- Worker tidak dijalankan otomatis oleh FastAPI. Operasional harus mengelola satu instance dan memilih ticker secara eksplisit.
- Tidak menambah data dummy, tidak menjalankan test/lint/build, dan belum melakukan verifikasi runtime worker atau endpoint pada database lokal.

## 2026-11-25 — Ringkasan fundamental point-in-time

- Tambah query untuk mengambil observasi terakhir per metrik dan sumber berdasarkan `fiscal_period`, `available_at`, dan `fetched_at`.
- Tambah endpoint terproteksi `GET /api/v1/stocks/{symbol}/fundamentals/summary` dengan filter sumber dan waktu acuan.
- Data yang diimpor setelah waktu acuan tidak ikut ditampilkan; tidak ada nilai rasio buatan atau data dummy.
- Frontend menampilkan ringkasan metrik terbaru beserta periode, unit, sumber, dan waktu ketersediaan.
- Menggunakan skema `stock_fundamental` yang sudah ada; tidak perlu migrasi.
- Test/lint/build tidak dijalankan sesuai instruksi pengguna. Verifikasi runtime lokal masih diperlukan.

## 2026-11-25 — Fondasi parser XBRL IDX (read-only)

- Menambahkan parser lokal untuk XBRL instance XML dengan batas ukuran/jumlah context/dimensi/fakta, SHA-256, metadata filing, context period/entity, dimensi, unit, decimals/precision, dan nilai mentah.
- Parser menggunakan defusedxml, menolak DTD/entity, tidak mengambil taxonomy/linkbase dari jaringan, tidak mengakses database, dan tidak mengisi stock_fundamental.
- Menambahkan migrasi draft 023_xbrl_ingestion untuk metadata dokumen dan fakta mentah dengan provenance serta indeks JSONB dimensi. Migrasi belum dijalankan.
- Belum ada mapping konsep, konversi unit, rasio turunan, atau skor. Seluruh hasil berstatus parsed_unmapped sampai taxonomy version dan entry point dipetakan serta direview.
- Tidak ada data dummy. Tidak menjalankan test/lint/build/migrasi sesuai instruksi pengguna.


## 2026-11-25 — Katalog taxonomy XBRL lokal

- Menambahkan `catalog_xbrl_taxonomy.py` untuk membaca ZIP taxonomy lokal tanpa mengekstrak file atau mengakses jaringan.
- Katalog mengumpulkan konsep XSD, namespace, tipe, period type/balance jika dideklarasikan, label linkbase, serta relasi presentation/calculation/definition yang locator-nya dapat di-resolve.
- Menambahkan batas ukuran arsip/anggota/jumlah file dan validasi path ZIP; output mencatat SHA-256 dan tetap berstatus `taxonomy_catalog_unreviewed`.
- Kandidat entry point berbasis nama file hanya petunjuk, bukan keputusan final. Metadata taxonomy package, schemaRef, lexical QName resolution lengkap, custom arcrole, formula, dan table linkbase masih perlu pendalaman.
- Referensi resmi IDX Taxonomy 2020 tercantum pada halaman XBRL IDX; paket dan hak penggunaan tetap harus diverifikasi sebelum diproses.
- Tidak ada mapping fundamental spekulatif, data dummy, test/lint/build, atau migrasi.


## 2026-11-25 — Resolusi taxonomy package dan QName

- Katalog taxonomy kini membaca metadata `taxonomyPackage.xml` bila tersedia, termasuk metadata paket dan deklarasi entry point beserta dokumen yang dirujuk.
- Resolusi locator linkbase diperketat: hanya URI relatif yang menunjuk anggota ZIP lokal dan ID schema yang cocok; URI eksternal serta path yang keluar dari arsip tidak diikuti.
- Menambahkan QName hasil resolusi namespace untuk atribut konsep `type` dan `substitutionGroup`, sambil mempertahankan nilai lexical asli.
- Kandidat entry point berbasis nama file tetap dipisahkan dari deklarasi entry point paket; keduanya tidak otomatis dianggap mapping final.
- Tidak ada data dummy, test/lint/build, atau migrasi. Semua migrasi tetap ditahan sampai akhir proyek.


## 2026-11-25 — Resolusi dokumen entry point dan dependensi schema

- Deklarasi dokumen entry point pada taxonomy package kini disertai status resolusi ke anggota ZIP lokal serta indikasi apakah target merupakan XSD.
- Referensi `xs:import`, `xs:include`, dan `xs:redefine` mempertahankan `schemaLocation` asli dan menambahkan target anggota ZIP bila ditemukan.
- Resolusi tetap lokal, tidak mengunduh referensi, dan menolak URI eksternal atau path yang keluar dari arsip.
- Tidak ada mapping fundamental otomatis, data dummy, test/lint/build, atau migrasi.


## 2026-11-25 — Metadata dimensi XBRL

- Tambahkan petunjuk klasifikasi konsep `dimension`, `hypercube`, `domain`, dan `ordinary` berdasarkan substitution group; nilai QName asli tetap dipertahankan.
- Simpan `typedDomainRef` pada deklarasi konsep XSD bila tersedia.
- Relasi linkbase kini mempertahankan atribut arc lengkap selain metadata inti, termasuk targetRole, contextElement, closed, usable, priority/use, dan atribut lain untuk audit.
- Ini belum melakukan traversal targetRole atau validasi applicability hypercube/dimension; data tetap metadata mentah dan belum menjadi mapping fundamental.
- Tidak ada data dummy, test/lint/build, atau migrasi.


## 2026-11-25 — Relationship set dan context instance XBRL

- Tambahkan pengelompokan relationship set berdasarkan kind, extended link role, dan arcrole tanpa membuang atribut arc.
- Jika ZIP berisi XBRL instance XML, katalog mengekstrak context ID, identifier entitas, instant/startDate/endDate/forever, explicitMember, typedMember, segment, dan scenario.
- Typed member dipertahankan sebagai XML mentah; tidak dilakukan interpretasi nilai dimensi atau mapping akun.
- Context extraction dibatasi 100.000 context; pembacaan tetap lokal, read-only, dan menggunakan parser XML yang menolak DTD/entity.
- Tidak ada data dummy, test/lint/build, atau migrasi. Semua migrasi ditahan sampai akhir proyek.


## 2026-11-25 — Resolusi fakta ke context XBRL

- Parser instance kini hanya mengindeks elemen XBRLI context dan elemen XBRLDI explicitMember/typedMember pada segment/scenario.
- Context tanpa ID dan ID context duplikat ditolak agar fakta tidak diam-diam terhubung ke context yang salah.
- Metadata context menyimpan entity identifier/scheme, bentuk periode instant/duration/forever, serta dimensi dengan lokasi segment atau scenario.
- Fakta menyimpan status resolusi context `resolved` atau `unresolved`; context yang tidak ditemukan tetap ditandai, tidak dibuat-buat.
- Tidak ada pemetaan akun, pengubahan nilai, data dummy, test/lint/build, atau migrasi.


## 2026-11-25 — Resolusi taxonomy dimensi XBRL

- Klasifikasi substitutionGroup untuk dimensionItem, hypercubeItem, dan domainItem kini menggunakan QName yang di-resolve ke namespace XBRL Dimensions, bukan suffix prefix lexical.
- `typedDomainRef` diselesaikan setelah semua schema diindeks dan menggunakan path ZIP lengkap + fragment untuk menghindari benturan ID lintas direktori.
- `typedDomainRef` dengan referensi lokal tanpa path dapat diselesaikan terhadap schema asal.
- Tambahkan katalog relasi standard XBRL Dimensions (all/notAll/hypercube-dimension/dimension-domain/domain-member/dimension-default) beserta jenis endpoint, targetRole, contextElement, closed, usable, priority, dan use.
- Hasil tetap metadata taxonomy; belum ada traversal targetRole, effective relationship resolution, atau validasi context/hypercube.
- Tidak ada data dummy, test/lint/build, atau migrasi.


## 2026-11-25 — Effective XBRL Dimensions relationship network

- Tambahkan pemilihan arc efektif berdasarkan grup link role/arcrole/source/target, nilai priority, dan use=prohibited; arc mentah tetap disimpan untuk audit.
- Tambahkan traversal terbatas mengikuti targetRole untuk rangkaian all/notAll → hypercube-dimension → dimension-domain → domain-member.
- Keluaran memisahkan jalur hypercube-dimension dan dimension-member, mempertahankan konteks role dan atribut closed/contextElement/usable.
- Traversal dibatasi 10.000 jalur dan kedalaman 64 serta menggunakan visited-state untuk menghindari siklus.
- Ini resolver awal, belum mencakup seluruh equivalence/effective relationship rules, validasi context, default member enforcement, atau full XBRL Dimensions conformance.
- Tidak ada data dummy, test/lint/build, atau migrasi.


## 2026-11-25 — Pemeriksaan struktural XBRL context dimensions

- QName dimension dan explicit member pada context instance kini di-resolve menggunakan deklarasi namespace dokumen instance.
- Tambahkan pemeriksaan dimension duplikat, konsep dimension, explicit member, keanggotaan domain/member network, dan larangan melaporkan default member secara eksplisit.
- Typed member menyimpan QName root element dan dibandingkan dengan konsep typedDomainRef yang ter-resolve.
- Hasil per context memisahkan invalid, needs_review, dan structurally_unchecked; bukti taxonomy yang tidak tersedia ditandai unknown, bukan dianggap valid.
- Applicability hypercube terhadap primary item belum dapat diputuskan karena parser belum menghubungkan fakta dengan context dalam tahap ini; contextElement/closed dan validasi XML Schema typed content juga belum lengkap.
- Tidak ada data dummy, test/lint/build, atau migrasi.


## 2026-11-25 — Evaluasi applicability fakta dan hypercube XBRL

- Menambahkan tool read-only untuk menggabungkan hasil parser instance dengan katalog taxonomy lokal.
- QName fakta dicocokkan dengan konsep taxonomy sebagai kandidat primary item, lalu relasi `all`/`notAll` dihubungkan ke jalur hypercube-dimension dan dimension-member.
- Evaluasi awal memeriksa contextElement segment/scenario, required dimension, default member implisit, explicit member, `usable=false`, dan closed hypercube.
- Status per fakta memisahkan invalid, needs_review/unknown, unresolved context, primary item yang tidak dikenal, serta fakta tanpa relasi hypercube.
- Hasil hanya inspeksi struktural. Aturan XBRL relationship/effective relationship lengkap, conjunction antar ELR, typed-domain schema, dan full conformance belum dijamin.
- Tidak ada data dummy, test/lint/build, atau migrasi. Belum ada klaim validasi menggunakan paket IDX dan filing nyata.


## 2026-11-25 — Review normalisasi nilai fakta XBRL

- Menambahkan pemeriksaan read-only atas signature entitas, periode, dimensi, unit, nilai raw/numeric, serta metadata `decimals` dan `precision`.
- Duplicate facts dikelompokkan berdasarkan konsep, context, unit, dan language; nilai identik maupun konflik tetap berstatus needs_review, bukan keputusan conformance.
- Nilai asli tidak diubah/dibulatkan dan tidak ada konversi skala atau unit otomatis.
- Tidak ada koneksi database, request jaringan, data dummy, test/lint/build, atau migrasi.
- Belum ada validasi terhadap paket taxonomy dan filing IDX nyata; hasil belum untuk fundamental scoring atau sinyal transaksi.


## 2026-11-25 — Registry mapping akun XBRL per sektor

- Menambahkan validator registry mapping QName taxonomy ke metrik fundamental per sektor.
- Registry diikat ke fingerprint himpunan konsep taxonomy dan metadata versi/entry point; mismatch menjadi error.
- Mapping approved wajib memiliki evidence, reviewer, timestamp, periodType, unit policy, dan dimensions policy.
- Mencegah konflik dua konsep untuk satu pasangan sektor/metrik tanpa aturan agregasi eksplisit.
- Tidak mengisi mapping IDX spekulatif; belum ada paket taxonomy resmi dan filing nyata yang diverifikasi pada tahap ini.
- Tidak ada database write, jaringan, dummy data, test/lint/build, atau migrasi.


## 2026-11-25 — Review issuer-to-entry-point IDX XBRL

- Menambahkan pemeriksa CSV assignment emiten ke delapan entry point IDX Taxonomy 2020 dengan effective date, source URL, available_at, dan evidence reference.
- Membedakan entry point pelaporan XBRL dari klasifikasi sektor IDX-IC; tidak menebak sektor dari ticker atau nama.
- Semua hasil tetap `needs_review` dan runtime-ineligible sampai diverifikasi secara independen terhadap daftar resmi IDX.
- Referensi resmi IDX XBRL dan guidebook dicatat di dokumentasi.
- Tidak ada data emiten contoh/dummy, database, jaringan, test/lint/build, atau migrasi.


## 2026-11-25 — Canonical fundamental metric dictionary for XBRL

- Menambahkan kamus semantik untuk seluruh kode metrik fundamental yang diterima importer saat ini.
- Menandai metrik turunan (PER, PBV, ROE, DER, growth) agar tidak dipetakan langsung ke satu fakta XBRL.
- Menahan `dividend` karena definisi legacy belum membedakan total dividen, dividen per saham, dan dividend yield.
- Menambahkan validator registry yang memeriksa kode metrik, period type, dan kebijakan unit/dimensi; seluruh hasil tetap runtime-ineligible.
- Tidak membuat mapping konsep per sektor karena paket taxonomy dan filing resmi belum diperiksa.
- Tidak ada database, dummy data, test/lint/build, atau migrasi.


## 2026-11-25 — Sector accounting review policy

- Menambahkan checklist review akuntansi untuk profil banking, insurance, securities, financing, dan non-financial operating issuer.
- Profil tersebut hanya archetype review, bukan kode sektor IDX-IC dan bukan klasifikasi emiten.
- Memperketat validator mapping: status approved memerlukan provenance klasifikasi emiten bertanggal efektif, evidence profil, report scope, period alignment, unit/dimensions policy, dan accounting equivalence evidence.
- Validator kini selalu mengembalikan `runtime_eligible=0`; integrasi runtime memerlukan gate terpisah.
- Tidak ada concept-to-metric mapping, data emiten contoh, database, test/lint/build, atau migrasi.


## 2026-11-25 — XBRL filing period and scope review

- Menambahkan review metadata filing berbasis SHA-256 dokumen asli dan manifest provenance lokal.
- Memvalidasi jenis filing, periode, audit status, restatement, source evidence, report scope, taxonomy version, entry point, serta waktu publikasi/pengambilan.
- Membentuk kandidat perbandingan hanya jika emiten, periode, scope, taxonomy version, dan entry point cocok.
- Tidak memilih filing authoritative secara otomatis; semua hasil tetap `runtime_eligible=false`.
- Tidak ada data filing/emiten contoh, dummy data, database, test/lint/build, atau migrasi.


## 2026-11-25 — XBRL interim period reconciliation review

- Menambahkan review durasi XBRL untuk membedakan context kumulatif YTD/annual dari durasi lain berdasarkan fiscal year start yang diverifikasi.
- Membentuk kandidat delta antar-endpoint kumulatif dengan konsep, unit, dimensi, entitas, scope, taxonomy, entry point, dan fiscal-year start yang sama.
- Menyimpan waktu publikasi kedua sumber dan `candidate_available_at`; restatement yang terbit belakangan tidak dapat dipakai sebelum kedua sumber tersedia.
- Kandidat tetap `needs_human_review` dan `runtime_eligible=false`; tidak menghitung TTM, tidak menulis database, dan tidak melakukan normalisasi otomatis.
- Tidak ada data emiten contoh/dummy, test/lint/build, atau migrasi.


## 2026-11-25 — XBRL TTM candidate review

- Menambahkan `review_xbrl_ttm.py` untuk membentuk kandidat TTM dari empat delta periode durasi yang tepat berurutan.
- Memastikan identitas emiten, konsep, unit, dimensi, entitas, report scope, taxonomy version, dan entry point sama; mendukung lintas batas fiscal year.
- Menetapkan candidate availability berdasarkan publikasi paling akhir dari sumber delta.
- Seluruh nilai tetap kandidat review, bukan TTM final; tidak ada database, mapping fundamental, test/lint/build, atau migrasi.

## XBRL fundamental mapping preview

- Menambahkan jembatan read-only dari fakta instance XBRL ke kandidat metrik fundamental kanonis.
- Wajib exact taxonomy fingerprint dan QName, filing approval manifest, klasifikasi issuer efektif yang approved, bukti mapping approved, izin metric dictionary, report-scope/period policy, serta allowlist unit/dimensi persis.
- Menjaga provenance filing/dokumen, context, dimensi, decimals/precision, bukti reviewer, dan point-in-time availability.
- Semua output tetap needs_human_review dan runtime_eligible=false; tidak memanggil importer, scoring, database, atau migration.
- Tidak ada mapping konsep IDX atau klasifikasi issuer aktual yang diisi karena paket taxonomy resmi dan bukti filing issuer belum divalidasi.
- Tidak ada dummy data, test, lint, build, atau migration.

## Fundamental calculation engine (review only)

- Menambahkan kalkulator offline untuk ROE, DER, revenue/earnings growth, PER, dan PBV dari observasi kanonis yang memiliki approval terpisah.
- ROE mensyaratkan ekuitas instant pembuka dan penutup periode untuk rata-rata ekuitas; DER generik diblokir untuk banking, insurance, dan securities.
- Growth memerlukan durasi sama, report scope/mata uang sama, dan periode bersebelahan; PER/PBV memerlukan timestamp harga dan share basis cocok.
- Menjaga observation IDs, filing refs, SHA-256, serta available_at; hasil selalu needs_human_review dan runtime_eligible=false.
- Tidak ada database, provider/network, importer, scoring, dummy data, tests, lint, build, atau migration.

## Unified stock scoring (review only)

- Menambahkan agregator domain score fundamental, technical, valuation, dan risk berdasarkan policy sektor yang disetujui.
- Approval skor diikat ke symbol/domain/value/source_ref/available_at; timestamp dibatasi as-of.
- Wajib klasifikasi emiten dan policy sektor approved, bobot empat domain tepat berjumlah 1, risk score, serta minimum weight coverage.
- Menampilkan coverage; missing domain tidak dianggap bernilai nol. Risk veto dapat menahan label BUY/HOLD candidate.
- Tidak mengisi bobot/threshold sektor tanpa metodologi dan review; seluruh hasil needs_human_review dan runtime_eligible=false.
- Tidak ada database, provider/network, order, dummy data, test, lint, build, atau migration.

## News intelligence review pipeline (offline)

- Menambahkan validasi source registry dan HTTPS domain allowlist, timestamp as-of, canonical URL, deduplikasi content hash.
- Menambahkan issuer matching berbasis exact approved aliases, kategori event, serta keyword sentiment Indonesia/Inggris yang transparan.
- Mempertahankan provenance sumber, URL, published/fetched time, dan SHA-256 konten.
- Seluruh artikel tetap needs_human_review dan runtime_eligible=false; tidak ada network, scraping, DB writes, atau trading signal.
- Lexicon bukan NLP finansial; negasi, konteks, dan causal impact belum ditangani.
- Tidak ada dummy data, test, lint, build, atau migration.

## IHSG & market intelligence review (offline)

- Menambahkan benchmark review: SMA20/SMA50, return 20 sesi, volatilitas historis 20 return yang dianualisasi, dan regime candidate yang explainable.
- Menambahkan market breadth: advancers/decliners/unchanged, advance-decline ratio, net breadth, persentase, volume, serta traded value.
- Menambahkan sector breadth dari label sektor yang disediakan sebagai metadata.
- Memvalidasi tanggal sesi, timestamp timezone-aware, source approval/evidence, HTTPS source URL, angka finite, dan duplikasi symbol.
- Cakupan breadth hanya dari konstituen valid yang diberikan; tidak mengklaim cakupan penuh IDX.
- Output tetap needs_human_review dan runtime_eligible=false. Belum ada provider ingestion, API, dashboard, DB writes, atau corporate-action adjustment.
- Tidak ada dummy data, test, lint, build, atau migration.

## Portfolio intelligence snapshot analytics

- Menambahkan endpoint analytics per portofolio dengan sumber harga tunggal dan otorisasi portfolio.view + market.view.
- Menghitung equity, modal bersih, realized/unrealized/total P&L, return sederhana, fee aktif, bobot posisi, cash weight, top-5 concentration, HHI, dan effective number of positions.
- Mengabaikan transaksi/mutasi yang sudah dibatalkan melalui reversal agar ledger tidak double-count.
- Missing market price tidak diubah menjadi nol; total valuation dan weight menjadi null jika tidak lengkap.
- Historical drawdown/time-weighted return, dividend tracking, dan sector allocation ditandai belum tersedia karena fondasi data belum mendukungnya.
- Tidak ada migration baru, provider fetch, dummy data, test, lint, atau build.

## Portfolio historical performance reconstruction

- Menambahkan endpoint performance untuk merekonstruksi equity per sesi dari ledger transaksi, reversal, deposit/withdrawal, dan candle harian satu source.
- Menghasilkan daily return, TWR, annualized volatility, serta maximum drawdown hanya jika semua sesi lengkap.
- Tidak melakukan forward-fill harga; posisi tanpa close pada sesi tersebut menandai sesi incomplete.
- Menggunakan tanggal kalender Asia/Jakarta; intraday timing eksekusi relatif terhadap market close tidak tersedia dari ledger.
- Membatasi 500 candle per simbol, 100 simbol, dan 100.000 ledger entries per request.
- Corporate action, dividen, ticker changes, dan delisting belum direkonstruksi. Hasil review-only.
- Tidak ada migration baru, dummy data, test, lint, atau build.

## Portfolio historical risk exposure

- Menambahkan endpoint risk untuk bobot saham, historical VaR 95/99, expected shortfall 95%, annualized volatility, dan pairwise correlation.
- Return harian harus tersedia pada tanggal yang sama untuk seluruh posisi; minimal 60 observasi bersama.
- Tidak ada forward-fill, inferensi sektor, corporate-action adjustment, atau risiko kas yang direkayasa.
- Model adalah current-weight historical shock, bukan backtest dengan bobot historis dinamis.
- Tidak ada migration, provider calls, dummy data, tests, lint, atau build.

## ML & Backtesting research improvements

- Memperluas metrik backtest SMA point-in-time: CAGR, annualized volatility, Sharpe risk-free nol, benchmark buy-and-hold, completed trades, win rate, profit factor, average realized P/L, dan exposure.
- Memberi versi strategi eksplisit `sma_5_20_point_in_time_v2`; hasil incomplete tetap menahan metrik agregat.
- Memperluas logistic baseline dengan expanding-window walk-forward tiga fold, purge label horizon di batas fold, scaler per training fold, confusion matrix, precision/recall, Brier uncalibrated, dan majority baseline.
- Feature version dinaikkan ke `close_features_v2`; model tetap research-only dan belum dikalibrasi.
- Menghapus skrip backtest duplikat dan mengembangkan engine/module backtest yang sudah ada.
- Tidak menjalankan training, backtest, test, lint, build, atau migration. Tidak ada data dummy.

## Research-only model preview

- Menambahkan endpoint preview untuk logistic baseline berstatus research dengan feature version yang persis cocok.
- Mengikat as-of ke training cutoff; candle hanya dipakai bila source_timestamp dan fetched_at sudah tersedia pada waktu acuan.
- Memeriksa artifact SHA-256, kebutuhan 21 candle, dan kesegaran harga maksimum 10 hari kalender.
- Mengembalikan probabilitas arah lima observasi yang belum dikalibrasi beserta fitur dan provenance; tidak mengeluarkan sinyal BUY/HOLD/SELL atau order.
- Tidak ada migration, training runtime, provider calls, dummy data, test, lint, atau build.

## Multi-strategy backtesting

- Menambahkan pilihan SMA 5/20 crossover, EMA 9/21 crossover, dan RSI Wilder 14 mean-reversion (entry cross di atas 30, exit pada 55) pada backtest long/cash.
- Semua sinyal memakai histori yang tersedia sebelum sesi eksekusi; fill/stop dan risk sizing yang sudah ada tetap berlaku.
- Versi strategi berbeda disimpan pada riwayat backtest; tidak ada migrasi skema karena parameter/hasil berada pada JSON dan strategy_version string.
- Tidak ada optimasi parameter, short/leverage, provider calls, dummy data, test, lint, build, atau migration.


## Dividend ledger and issuer sector classification

- Menambahkan arah mutasi kas `DIVIDEND`; penerimaan menambah kas dan hasil investasi, bukan modal eksternal. Reversal dividen juga tidak dihitung sebagai deposit/withdrawal pada TWR.
- Migration 024 memperluas constraint cash ledger; migration 025 menambahkan registry klasifikasi IDX-IC dengan effective dates, HTTPS source, availability, evidence, status review, reviewer, dan audit.
- Importer CSV memasukkan klasifikasi sebagai pending; tidak ada emiten/sektor contoh atau inferensi otomatis.
- Endpoint admin permissioned mendukung review approve/reject dengan audit trail.
- Sector allocation hanya menghitung klasifikasi approved yang efektif; konflik dan emiten tanpa klasifikasi ditampilkan terpisah.
- Kedua migration belum dijalankan. Tidak ada data emiten dummy, test, lint, atau build.

## 2026-11-26 — Koneksi login lokal

- Proxy Vite dan launcher backend menggunakan port 8000 sesuai pilihan pengguna. Saat diperiksa port 8000 digunakan layanan lain yang mengembalikan 404; port harus tersedia sebelum backend dijalankan di sana.
- Test otomatis tidak dijalankan sesuai aturan proyek.

## 2026-11-26 — Sintaks layanan portofolio

- Memperbaiki kurung kurawal yang hilang pada URL performa portofolio yang menyebabkan Vite gagal memproses JavaScript.
- Test otomatis tidak dijalankan sesuai aturan proyek; pemeriksaan dilakukan melalui respons modul Vite.

## 2026-11-26 — Market Intelligence: coverage, source selection, and confidence governance

- Branch-only work: `feat/market-data-coverage-trust`. Changes are not merged.
- Added migration `027_issuer_master_metadata` (not executed) for optional IDX listing date and listed-share count. The CSV importer now reads code, issuer name, listing date, listed shares, and listing board when available.
- Added `GET /api/v1/market-intelligence/coverage` (permission `market.view`) to report active imported-universe size, symbols with stored/fresh/stale/future prices, signal coverage, valid BUY/HOLD/SELL counts, NO SIGNAL counts, issuer-master import provenance, and per-source latest market/import timestamps.
- Market-data CLI sync now records provider running/ok/failed state in the existing `provider_sync` table. The system status endpoint exposes all provider statuses, including last attempt and last success.
- Added Windows Task Scheduler registration, runner/logging, and removal PowerShell scripts. They are source-only helpers for a per-user logon task; they have not been run or installed on the user's PC and do not enable Yahoo collection.
- Market Intelligence publication now selects one freshest eligible stored price source per active issuer and signal date (tie preference: Api.co.id, Yahoo Finance, then other sources). The read API deduplicates historical multi-source rows per issuer before applying the requested signal filter, so one issuer is not counted repeatedly.
- Removed the heuristic-derived numeric confidence. The API now returns confidence as null until a calibrated model and out-of-sample evaluation exist. The 0–100 technical score remains a heuristic score, not a probability.
- Signal inputs are now bounded to the WIB end-of-signal-date cutoff: market date, source timestamp, and fetched-at time must not be after the cutoff. Fundamental scoring uses the same cutoff to prevent late-imported observations from leaking into historical signal evaluation.
- Yahoo Finance OHLCV collection is no longer enabled by default in the batch universe importer, direct OHLCV CLI, or nightly orchestrator. Both the batch and direct `sync_market.py` command require explicit `--allow-unofficial-yahoo`; the orchestrator passes it only when explicitly opted in. This opt-in does not grant multi-user redistribution rights.
- Updated `docs/market-intelligence-free-sources.md` to state the actual source limitations and expose the coverage endpoint.
- Database migrations: none created or executed. Migrations 026 and 027 are required before the new coverage endpoint and enriched universe importer can run against a database.
- Added source-level tests for IDX CSV issuer metadata parsing, uncalibrated confidence suppression, and coverage endpoint permission/payload; these tests have not been run. Verification remains GitHub source review only. No Python execution, pytest, lint, frontend build, browser test, database query, migration, provider request, data sync, model training, or backtest was run.
- IDX source review: the official IDX Daftar Saham page currently shows 944 entries and exposes code, company name, and listing board. The importer now reads those optional fields. The CSV itself has not been downloaded or imported. Api.co.id documents 500 free hits/month for Daily, which is below one 944-symbol full-universe pass; Yahoo/yfinance remains personal/research-only. No OHLCV provider with verified multi-user rights and all-issuer coverage is configured. Api.co.id monthly hit consumption is not yet metered in the application; the operator must monitor its dashboard quota manually.
- Remaining blockers: RSS publisher feeds are not configured; official disclosures/macro feeds are not automated; scheduler is not installed as a Windows service/task; production ML remains untrained and unvalidated.
- Next: finish source-level cross-repo review, prepare a source/coverage readiness checklist, then hold all PRs for one coordinated final review. Do not merge without explicit user approval.

- Incremental OHLCV collection added to direct `sync_market.py` as explicit `--incremental`: it derives the request start from the latest stored symbol/source date, rechecks the last three calendar days by default to capture provider corrections, supports `--recheck-days 0–30`, and skips a symbol without a provider hit when the requested end date is already covered. Full/default-range behavior remains unchanged unless incremental mode is requested. Added pure-function test cases; not executed.
- Api.co.id Daily response parsing now validates the response envelope, row object types, metadata types, `as_of`, and cursor values. Repeated pagination cursors stop the sync rather than issuing duplicate page requests. Added malformed-response test cases; not executed.
- Documented the Api.co.id incremental operator command and the important limitations: each page consumes a hit, Free quota cannot cover all 944 symbols, and pagination cursors are not persisted between runs. Monthly quota metering is still not implemented.

- Nightly orchestrator now accepts repeated `--api-symbol` options for a deliberately budgeted Api.co.id subset and calls the incremental OHLCV collector with a configurable page cap (`--api-max-pages`, default 1). No symbols are requested from Api.co.id unless explicitly configured; full-universe collection is not implied. Added a source-level orchestration test; not executed.

- Windows Task Scheduler registration/runner now accept an optional bounded Api.co.id watch subset (`-ApiSymbol` / `-ApiMaxPages`) and pass it to the nightly incremental collector. Defaults remain no Api.co.id price requests. The PowerShell helpers are still source-only and have not been executed or installed.

- News Intelligence now enriches cached GDELT/RSS headlines at read time with exact ticker/issuer-name matches from the active IDX universe, approved effective IDX-IC sector classifications, and a deterministic Indonesian/English headline lexicon sentiment score with evidence tokens and method identifiers. This is an explainable heuristic, not ML, not article-body analysis, and not fact verification. Unmatched headlines remain visible without issuer tags. Unit tests were authored but not executed.

- News API metadata now returns individual sync statuses for GDELT and RSS provider IDs (`rss.*`) in addition to the legacy GDELT status field. This keeps the existing frontend status contract compatible while exposing configured feed health.

- Nightly Market Intelligence now preloads a bounded 7-day news window once per publication (not once per issuer), tags headlines against the active issuer master, uses only approved IDX-IC classifications available by the signal-date cutoff, deduplicates exact normalized headlines per issuer, and aggregates positive/negative/neutral counts. The signal score blends the existing technical/fundamental score at 90% with the headline sentiment component at 10%. Missing news is not imputed and leaves the prior score unchanged. Rationale and risk notes disclose the heuristic method and article count. This is still not ML, full-text analysis, fact-checking, or causal event analysis. Unit tests authored; not executed.

- Research ML evaluation now adds specificity, balanced accuracy, and positive-class F1 alongside accuracy, precision/recall, Brier, and majority baseline. Walk-forward summary explicitly reports whether weighted accuracy exceeds the majority baseline; status is `research_review_only`, `no_demonstrated_edge`, or `insufficient_walk_forward_evidence`. This remains research-only, uncalibrated and single-symbol/source; no production gate is passed by status alone. Tests authored/updated, not executed.

- Added `POST /api/v1/stocks/{symbol}/trading-plan?source=...` for an ATR(14)-based risk plan from stored OHLC candles. It returns user-supplied entry, 2x ATR stop distance with a 3% minimum distance, 1.5R/2R/3R targets, and a trailing stop that stays at Stop Loss until activation at +1R, then follows `max(stop_loss, peak_price - 2 x ATR14)`. It never places orders. Requires 15 candles; rejects invalid OHLC/entry and non-positive stop levels. This is a transparent heuristic and does not model gaps, fees, slippage, liquidity, corporate actions, or exchange price limits. Pure calculation tests authored; not executed.


- Market Intelligence now uses a fixed 20:45 WIB point-in-time cutoff for signal publication. Price/fundamental inputs, issuer classifications, and news headlines are restricted to observations available by that cutoff; same-day manual runs before 20:45 are capped at the current time to avoid future-data leakage. A regression test covers the cutoff helper; tests are not executed.

- Added a read-only `GET /api/v1/market-intelligence/market-regime` endpoint and a compact Market Intelligence panel for issuer breadth and IDX-IC sector participation. It reports advancers/decliners, average change, share above SMA20/SMA50, source coverage, and sector strength using one available stored price source. Regime is marked `INSUFFICIENT_DATA` below 30 covered issuers, below 30% universe coverage, or below 30 SMA20 observations. It is an issuer-breadth indicator, not an IHSG prediction. Tests authored; not executed.


## 2026-11-26 — Pengendalian kuota Api.co.id

- Menambahkan meter kuota bulanan persisten untuk Api.co.id dengan batas lokal default 500 hit/bulan dan konfigurasi per environment `API_CO_ID_MONTHLY_HIT_LIMIT`.
- Setiap halaman request melakukan reservasi atomik di PostgreSQL sebelum HTTP request dikirim. Reservasi tetap dihitung saat request jaringan/provider gagal karena status hit di sisi provider tidak dapat dipastikan dari sisi client.
- Mekanisme fail-closed: jika kuota habis atau tabel meter belum tersedia, request dihentikan sebelum menghubungi provider.
- Menambahkan migration `028_api_co_id_quota` untuk tabel `provider_api_usage`; migration dibuat tetapi belum dijalankan sesuai keputusan untuk menunda seluruh migrasi sampai tahap akhir.
- Skrip sinkronisasi menampilkan pemakaian meter lokal dan secara eksplisit membedakannya dari angka pemakaian resmi provider.
- Menambahkan pengujian untuk memastikan request tidak dikirim ketika reservasi kuota gagal dan batas bulan kalender.
- File: `app/modules/market/quota.py`, `app/modules/market/providers/api_co_id.py`, `app/core/config.py`, `scripts/market/sync_market.py`, `migrations/versions/028_api_co_id_quota.py`, `tests/test_market.py`.
- Pengujian belum dijalankan; migrasi belum dijalankan. Meter ini menghitung reservasi request dari aplikasi, bukan mengklaim sebagai sumber angka billing resmi Api.co.id.
- Berikutnya: implementasi checkpoint cursor pagination yang tahan restart dan mempertahankan parameter rentang request.


## 2026-11-26 — Resume pagination data pasar

- Menambahkan checkpoint pagination per provider dan simbol, menyimpan rentang request, mode incremental, cursor opaque, serta waktu pembaruan.
- Sinkronisasi Api.co.id kini melanjutkan cursor yang tersimpan pada eksekusi berikutnya dan menghapus checkpoint setelah halaman terakhir selesai.
- Penyimpanan OHLCV dan pembaruan cursor dilakukan dalam transaksi database yang sama agar cursor tidak maju sebelum bar halaman berhasil disimpan.
- Jika parameter rentang/mode berubah, checkpoint lama dibuang dan sinkronisasi dimulai sesuai parameter baru. Cursor tidak ditampilkan ke log.
- Menambahkan migration `029_market_sync_checkpoint`; migration belum dijalankan.
- Menambahkan pengujian adapter untuk memastikan request berikutnya memakai cursor tersimpan. Pengujian belum dijalankan.
- File: `app/modules/market/providers/api_co_id.py`, `scripts/market/sync_market.py`, `migrations/versions/029_market_sync_checkpoint.py`, `tests/test_market.py`, `.env.example`.
- Batasan: checkpoint bersifat per simbol dan provider. Jika proses berhenti di tengah satu pemanggilan multi-page sebelum fungsi mengembalikan hasil, cursor terakhir yang sudah tersimpan tetap aman, tetapi halaman sejak checkpoint tersebut dapat diminta ulang. Meter kuota tetap menghitung setiap request.
- Berikutnya: review integrasi quota/checkpoint, kemudian lanjutkan jalur ML dan audit fitur.


## 2026-11-26 — Gerbang kesiapan produksi ML

- Menambahkan evaluasi deployment gate eksplisit pada baseline logistic research.
- Model kini mencatat setiap blocker produksi: jumlah fold walk-forward, bukti mengungguli baseline mayoritas, kalibrasi probabilitas, evaluasi biaya transaksi/slippage, validasi lintas emiten, validasi lintas regime pasar, dan monitoring produksi.
- Baseline tetap berstatus research-only; gate selalu menolak promosi selama persyaratan bukti dan validasi belum dipenuhi. Tidak ada probabilitas yang diubah menjadi sinyal BUY/HOLD/SELL.
- Menambahkan assertion pengujian pada metadata evaluasi model. Pengujian belum dijalankan.
- Frontend Registry Model menampilkan daftar alasan model masih terkunci untuk produksi.
- File: `app/modules/models/training.py`, `tests/test_models.py`, `src/pages/Models.vue`.
- Belum ada training, kalibrasi, walk-forward run, atau backtest biaya transaksi pada dataset aktual. Ini tetap pekerjaan verifikasi berbasis data nyata dan tidak dapat diselesaikan dengan mengubah kode saja.


- Audit tambahan pada resume pagination menemukan bahwa perubahan nilai `--recheck-days` belum membatalkan checkpoint incremental lama. Checkpoint kini mengikat nilai overlap yang dipilih, selain mode, rentang tanggal, dan status penggunaan `--from`. Migration 029 menambahkan kolom nullable `recheck_days` beserta constraint 0–30; tes regresi ditambahkan. Migration dan tes tetap ditunda.


## 2026-11-26 — Kualitas timestamp RSS dan status feed

- Parser RSS/Atom tidak lagi mengisi tanggal publikasi yang hilang atau rusak dengan waktu saat ini. Headline tanpa timestamp publikasi yang dapat dipercaya dilewati agar tidak menjadi katalis palsu.
- Status provider RSS kini secara default dicatat terpisah per hostname feed dengan ID stabil; operator tetap dapat memberi label provider eksplisit.
- Menambahkan tes untuk headline bertanggal, tanpa tanggal, tanggal invalid, dan ID provider per host. Tes belum dijalankan.
- File: `scripts/news/sync_rss.py`, `tests/test_news.py`.


## 2026-11-26 — Worker berita RSS berkala

- Worker berita 15-menit kini mendukung feed RSS/Atom HTTPS berulang melalui argumen `--feed`, selain GDELT.
- Menambahkan fungsi `sync_feed` yang dapat dipakai worker untuk mengambil, memvalidasi, menyimpan headline, dan mencatat status setiap host secara terpisah.
- Feed tidak diaktifkan otomatis karena daftar URL dan hak penggunaan/redistribusi perlu dikonfirmasi. Worker tetap memakai GDELT bila tidak ada `--feed`.
- Menambahkan tes workflow RSS tunggal; tes belum dijalankan.
- File: `scripts/news/news_worker.py`, `scripts/news/sync_rss.py`, `tests/test_news.py`.


## 2026-11-26 — Katalog sumber berita

- Menambahkan katalog kandidat RSS CNBC Indonesia Market dan CNN Indonesia Ekonomi, serta halaman primer IDX untuk keterbukaan informasi/aksi korporasi.
- CNA Business dicatat sebagai sumber yang tidak diaktifkan karena halaman publisher membatasi penggunaan RSS untuk pribadi dan non-komersial.
- Tidak ada feed yang otomatis diaktifkan; URL dan hak penggunaan/redistribusi harus ditinjau sebelum dimasukkan ke worker multi-user.
- File: `docs/news-source-catalog.md`.


## 2026-11-26 — Scheduler berita Windows

- Audit source menemukan dua skrip PowerShell Market Intelligence memiliki blok terduplikasi/terpotong; keduanya ditulis ulang lengkap untuk validasi parameter, logging, rotasi log, dan pendaftaran task saat logon.
- Menambahkan task scheduler terpisah untuk news worker GDELT/RSS 15-menit, termasuk runner, pendaftaran, dan penghapusan task.
- RSS feed hanya diteruskan jika operator mengonfigurasikannya; tidak ada URL feed yang otomatis diaktifkan.
- Semua skrip scheduler bersifat source-only. Tidak ada task yang didaftarkan atau dijalankan pada komputer pengguna.
- File: `scripts/windows/register_market_intelligence_task.ps1`, `scripts/windows/run_market_intelligence_scheduler.ps1`, `scripts/windows/register_news_worker_task.ps1`, `scripts/windows/run_news_worker.ps1`, `scripts/windows/unregister_news_worker_task.ps1`, `docs/news-source-catalog.md`.
- PowerShell belum dieksekusi atau diuji.


## 2026-11-26 — Audit akhir source code: kuota, pagination, kalender, dan dokumentasi

- Memperketat resume checkpoint pagination agar cursor hanya digunakan kembali ketika mode sinkronisasi, rentang tanggal, status penggunaan `--from`, dan nilai `--recheck-days` sama dengan permintaan sebelumnya. Migration `029_market_sync_checkpoint` menyimpan nilai overlap.
- Memperbaiki importer kalender: validasi seluruh CSV dilakukan sebelum transaksi, kolom wajib/asing diperiksa, URL provenance dibatasi HTTP(S), timestamp wajib memiliki zona waktu, duplikasi dalam file dilewati, batas 10.000 peristiwa, dan opsi `--dry-run` tidak membuka koneksi database.
- Memperbaiki path script pada tes importer kalender dan menambahkan pemeriksaan bahwa dry-run tidak menulis data. Tes tidak dijalankan sesuai instruksi penundaan verifikasi.
- Memperbaiki runbook agar pemeriksaan pasca-migrasi mengharapkan revision `029_market_sync_checkpoint`, bukan revision 027.
- Memperbaiki dokumentasi batas kuota agar memakai nama environment yang benar, misalnya `DEVELOPMENT_API_CO_ID_MONTHLY_HIT_LIMIT`, sesuai loader konfigurasi yang memakai prefix environment.
- Mendokumentasikan bahwa kalender saat ini adalah impor event manual, bukan kalender sesi resmi IDX; data makro/regulasi otomatis, aksi korporasi, harga seluruh emiten, dan ML produksi tetap bergantung pada sumber berizin, data aktual, atau validasi yang belum dilakukan.
- Pada saat catatan audit ini dibuat, branch backend masih terpisah dari `main`; migrasi database, test, build, lint, training, dan backtest belum dijalankan.


## 2026-11-26 — Rekonsiliasi branch main sebelum merge

- Mempertahankan workbook `data/import/Ringkasan Saham-20261125.xlsx` yang diunggah ke `main`.
- Mempertahankan panduan backend terbaru yang menjalankan `main.py` pada port 8000.
- Menggabungkan histori perubahan backend dan main dalam satu merge commit; tidak menjalankan migrasi atau sinkronisasi data.

## 2026-11-26 — Public BEI EOD summary foundation

- Menambahkan tabel `bei_eod_summary` terpisah dari `market_close`; ringkasan EOD tidak diperlakukan sebagai OHLC lengkap dan tidak dipakai untuk indikator OHLC.
- Menambahkan importer operator-driven untuk CSV/XLSX dengan `--dry-run`, validasi kode saham, tanggal, harga, volume, nilai transaksi, frekuensi, serta upsert idempotent.
- Importer tidak melakukan request/scraping ke situs BEI. File harus diunduh manual dari sumber resmi dan provenance HTTPS dicatat.
- Menambahkan repository dan endpoint terautentikasi `GET /api/v1/market/bei-eod`.
- Menambahkan dokumentasi batasan: EOD summary bukan tick-by-tick, bukan feed intraday, dan tidak boleh ditampilkan sebagai realtime/delayed 15 menit.
- Migration 031 belum dijalankan. Importer, endpoint, migration, dan frontend belum diuji/build; validasi ditunda karena workflow remote tidak menjalankan test tanpa persetujuan eksplisit.
- Belum ada data aktual yang diimpor. Dashboard akan menampilkan empty state sampai file resmi diimpor.


## 2026-11-26 — BEI EOD workbook and CI validation

- Validated the repository workbook `data/import/Ringkasan Saham-20261125.xlsx`; it has 945 issuer rows and the date is supplied explicitly as `2026-11-25` because the workbook column is `Tanggal Perdagangan Terakhir`, not a universal market-date field.
- Normalized BEI zero high/low sentinels to NULL for rows with no volume, transaction value, and frequency; retained reported nonzero closing values and mapped zero close to NULL only for those no-trade rows.
- CI importer tests and API route tests: 10 passed.
- Workbook dry-run: 945 valid, 0 rejected. Disposable PostgreSQL CI migration through `031_bei_eod_summary` succeeded; importer inserted 945 rows and repository read-back succeeded.
- Frontend production Vite build passed in GitHub Actions after fixing the pre-existing malformed `StockTicker.vue` aria-label template.
- Production database was not touched. No production import, deployment, or PR merge has been performed.

## 2026-11-26 — Audit validasi lanjutan

- Audit read-only coverage BEI EOD dan OHLCV, workbook, provider dan template scheduler; hasil serta tugas yang masih terblokir tercatat dalam docs/VALIDATION_REPORT.md.
- Backend pytest: 68 lulus, 19 dilewati; provider mock: 17 lulus; frontend npm.cmd run build berhasil. Tidak ada import, perubahan data, aktivasi scheduler atau request provider.

## 2026-11-26 ? Lanjutan acceptance

- Membandingkan empat tabel dengan backup pra-import tanpa restore; seluruh baris tabel tersebut identik. Endpoint EOD diuji dengan auth mock dan data aktual.
- Menambah tujuh tes edge risiko dan signal; pytest 75 lulus, 19 dilewati. Mengubah warna HOLD menjadi netral dan build frontend berhasil. Uji visual/login tetap terhalang; rincian ada di VALIDATION_REPORT.md.

## 2026-11-26 ? Penyelesaian audit formula

- Menambah test batas skor, warm-up indikator, volume nol, gap ATR, pembatas sizing dan timezone backtest. Regresi backend 88 lulus, 19 dilewati. Checklist diperiksa 10/10 dengan blocker eksternal terdokumentasi; belum siap produksi.

## 2026-11-26 ? Tindak lanjut trailing dan keamanan provider

- Backup diverifikasi dan migration 032 diterapkan pada development setelah uji di database test terpisah. State trailing advisory per posisi dan histori siklus ditambahkan; UI dan cakupan lifecycle masih memerlukan validasi.
- Fraksi harga berdasar previous tersedia dan redaksi sebagian jalur provider ditambahkan. Test terfokus 34 lulus; suite database test 115 lulus, 5 gagal; build frontend berhasil. Scheduler belum diubah atau diaktifkan.

## 2026-11-26 ? Trailing posisi, scheduler, dan dashboard BEI

- State dan histori trailing advisory untuk paper dan portofolio, migrasi additive 032/033 setelah backup, fraksi BEI berbasis close sebelumnya, redaksi output provider, advisory lock batch, dan penundaan health check.
- Dashboard menampilkan EOD BEI per 50 saham saat digeser; grafik dua titik menggunakan close sebelumnya dan close EOD, tanpa provider atau data sintetis.
- Regresi database test 127 lulus dengan 3 warning; test frontend 4 lulus dan build berhasil. Pengujian visual dan scheduler produksi belum dilakukan; OHLCV 944 simbol masih belum tersedia.

## 2026-11-26 ? Pencarian saham dari BEI

- Menambahkan pencarian master emiten BEI dan menjadikan BEI EOD sumber awal menu Data Saham; histori provider tetap terpisah dan eksplisit. Frontend fallback memakai EOD bila server belum memuat endpoint master.
- Menguji TLKM pada database development dengan auth mock, 129 test backend lulus, 6 test frontend lulus dan build berhasil. Server aktif belum memuat endpoint baru; tidak ada provider atau restart server dijalankan.

## 2026-11-26 — Pencarian dashboard dan tabel saham

- Menambahkan pencarian kode lengkap BEI EOD pada kartu dashboard tanpa memuat seluruh halaman data, serta tombol kembali ke daftar yang digeser.
- Mengubah Data Saham menjadi tabel EOD berpaginasi dengan pencarian emiten. Kolom Open ditandai tidak tersedia karena tidak tersimpan pada dataset EOD; tidak ada harga yang diperkirakan.
- Menghapus tautan Keamanan Akun duplikat dari sidebar; tautan menu profil tetap ada. Test frontend 7 lulus dan build berhasil; pengujian visual belum dilakukan.

## 2026-11-26 — Pagination dan satuan tabel saham

- Menambahkan pagination bernomor untuk tabel BEI EOD dengan 20 baris per halaman dan satu baris tambahan untuk mendeteksi halaman berikutnya; pencarian tetap menggunakan kode saham.
- Memperjelas satuan harga dan nilai transaksi dalam rupiah, volume dalam saham, dan frekuensi dalam kali. Test frontend 8 lulus dan build berhasil; pemeriksaan visual belum dilakukan.

## 2026-11-26 — Card Data Saham lebih ringkas

- Menggabungkan judul dan tabel Data Saham dalam satu card dengan padding ringkas. Build frontend berhasil; pemeriksaan visual belum dijalankan.

## 2026-11-26 — Padding Data Saham

- Memperkecil padding card, baris tabel, serta jarak pencarian dan pagination Data Saham. Build frontend berhasil; pemeriksaan visual belum dijalankan.

## 2026-11-26 — Jarak luar dan radius Data Saham

- Mengembalikan ruang di dalam card, memperkecil jarak antara card dan tepi area konten Data Saham, serta mengurangi radius sudut card. Build frontend berhasil; tampilan belum diperiksa secara visual.

## 2026-11-26 — Layout menu dan pagination Data Saham

- Menyatukan judul dan konten menu dalam card bersama, merapatkan jarak area konten, serta menghapus footer utama dan sidebar. Nama aplikasi pada title/header menjadi Newbie Stocks; logo putih berlatar biru untuk kedua tema.
- Data Saham menampilkan 10 baris per halaman dari 100 baris yang dimuat per kelompok; perpindahan di dalam kelompok menggunakan cache. Area halaman dibatasi tinggi layar dan tabel memakai scroll internal bila diperlukan.
- Test frontend 8 lulus dan build berhasil. Pemeriksaan visual berbagai ukuran layar belum dilakukan karena browser headless lingkungan tidak berjalan.

## 2026-11-26 — Detail saham BEI

- Setiap baris Data Saham dapat dibuka untuk melihat detail ringkasan EOD, termasuk harga, volume, nilai transaksi, frekuensi, waktu impor, dan tautan sumber BEI; nilai yang tidak tersedia tetap ditandai kosong.
- Menghapus keterangan Open dari halaman sesuai permintaan. Build frontend dan 8 test frontend berhasil; pemeriksaan interaksi visual belum dilakukan.

## 2026-11-27 — Scroll tabel Data Saham

- Menghapus scroll vertikal internal dan header melekat pada tabel BEI EOD; scroll horizontal tetap tersedia saat kolom tidak muat.
- Build frontend berhasil. Test ditunda sesuai aturan proyek; pemeriksaan visual dan responsif belum dilakukan.


## 2026-11-27 — Batas tinggi Data Saham

- Membatasi tinggi tab BEI EOD mengikuti area layar dan mengaktifkan scroll internal tabel jika isinya tidak muat; tab riwayat tetap mengikuti isi.
- Build frontend berhasil. Test ditunda sesuai aturan proyek; pemeriksaan visual dan responsif belum dilakukan.


## 2026-11-27 — Scroll halaman Data Saham

- Mengembalikan scroll halaman biasa pada tab BEI EOD; tabel tetap dapat digeser horizontal saat kolom tidak muat.
- Test dan pemeriksaan visual belum dijalankan; build sebelumnya berhasil sebelum penyesuaian ini.


## 2026-11-27 — Perbaikan scroll layout Data Saham

- Menghapus aturan layout khusus Data Saham yang menyembunyikan overflow sehingga area konten dapat digulir seperti halaman lain.
- Build frontend berhasil; test ditunda sesuai aturan proyek dan pemeriksaan visual belum dilakukan.


## 2026-11-27 — Tanggal default riwayat saham

- Filter riwayat harga penutupan menggunakan tanggal kemarin hingga hari ini berdasarkan zona waktu Jakarta, termasuk setelah reset.
- Build frontend berhasil; test ditunda sesuai aturan proyek.


## 2026-11-27 — Tampilan tab Data Saham

- Menghapus garis bawah pada tab BEI EOD dan Riwayat & Analisis; tab aktif ditandai dengan latar tema.
- Test dan pemeriksaan visual belum dijalankan.


## 2026-11-27 — Garis bawah teks tab Data Saham

- Menghilangkan dekorasi garis bawah dari tombol tab yang sebelumnya masih mengikuti gaya global.
- Build frontend dan git diff --check berhasil; test ditunda sesuai aturan proyek dan pemeriksaan visual belum dilakukan.


## 2026-11-27 — Audit integrasi Data Saham

- Memeriksa kontrak endpoint, pagination dan sumber grafik; memperbaiki retry BEI EOD agar mengulangi refresh atau offset yang gagal.
- Frontend: 8 test lulus, dependency check dan build berhasil. Backend: 106 test lulus, 23 dilewati dengan koneksi database dummy; tidak mengakses database pengguna. Browser QA dan uji integrasi database terisolasi belum dilakukan.


## 2026-11-27 — Status sumber pada Screener

- Screener menampilkan loading, sumber kosong, penolakan izin, dan kegagalan pemuatan sumber beserta tombol coba lagi; form dinonaktifkan saat sumber tidak tersedia.
- Build frontend dan 8 test frontend yang tersedia lulus; test tersebut tidak mencakup interaksi Screener. Pemeriksaan browser dan integrasi database tetap belum dilakukan.


## 2026-11-27 — Impor BEI EOD dan filter tanggal

- Memvalidasi 20 workbook pengguna untuk 19 tanggal; mengimpor 18 tanggal baru, mempertahankan data 25 November yang sudah ada. Database memuat 18.063 baris pada 19 tanggal 2–26 November. Dua puluh file unduhan termasuk duplikat dihapus sesuai permintaan pengguna.
- Menambahkan filter tanggal perdagangan pada tab BEI EOD; perbarui memuat kembali tanggal terbaru.
- Build frontend dan 8 test frontend lulus; pemeriksaan visual filter belum dilakukan.


## 2026-11-27 — Posisi filter tanggal BEI EOD

- Menempatkan tanggal BEI EOD dan filter perdagangan di sisi kanan judul, dengan susunan yang membungkus pada layar kecil.
- Build frontend dan pemeriksaan diff berhasil; pemeriksaan visual belum dilakukan.


## 2026-11-27 — Label tanggal BEI EOD

- Menghapus teks BEI EOD dan tanggal di samping filter; filter tanggal tetap tersedia. Test dan pemeriksaan visual tidak dijalankan untuk perubahan teks ini.


## 2026-11-27 — Label tombol tanggal terbaru

- Mengganti label Perbarui menjadi Tanggal terbaru agar fungsi memuat data tersimpan lebih jelas. Test dan pemeriksaan visual tidak dijalankan untuk perubahan label ini.


## 2026-11-27 — Ikon tanggal terbaru

- Mengganti label tombol tanggal terbaru dengan ikon refresh dan label aksesibilitas. Test dan pemeriksaan visual tidak dijalankan untuk perubahan tampilan ini.


## 2026-11-27 — Riwayat dan Analisis lebih ringkas

- Merapikan panel, simbol, dan jarak filter; memperjelas perbedaan sumber historis dan BEI EOD serta menampilkan status dan retry saat sumber gagal dimuat.
- Build frontend dan pemeriksaan diff berhasil; pemeriksaan visual belum dilakukan.


## 2026-11-27 — Ukuran ikon refresh

- Memperkecil ikon refresh dan tombol tanggal terbaru. Test dan pemeriksaan visual tidak dijalankan untuk perubahan tampilan ini.


## 2026-11-27 — Huruf kapital pencarian BEI EOD

- Kode saham pada pencarian BEI EOD otomatis menjadi huruf kapital saat diketik. Test dan pemeriksaan visual tidak dijalankan untuk perubahan kecil ini.


## 2026-11-27 — Tinggi tombol filter tanggal

- Menyamakan tinggi tombol refresh dan Tampilkan tanggal pada BEI EOD. Test dan pemeriksaan visual tidak dijalankan untuk perubahan tampilan ini.


## 2026-11-27 — Tinggi kolom tanggal

- Menyamakan tinggi input tanggal dengan tombol Tampilkan tanggal dan refresh. Test dan pemeriksaan visual tidak dijalankan untuk perubahan tampilan ini.


## 2026-11-27 — Penanda tanggal BEI EOD

- Menambahkan endpoint tanggal tersimpan dengan otorisasi market dan pagination; tanggal tersedia ditampilkan sebagai tombol pada filter BEI EOD.
- Test frontend 9 lulus, test endpoint backend 3 lulus, build frontend berhasil. Tampilan visual belum diperiksa.


## 2026-11-27 — Penanda di kalender BEI EOD

- Mengganti deretan tanggal tersedia dengan kalender yang menampilkan bintang merah pada tanggal yang memiliki data BEI EOD.
- Build frontend dan pemeriksaan diff berhasil; pemeriksaan visual dan interaksi kalender belum dilakukan.


## 2026-11-27 — Ukuran kalender BEI EOD

- Memperkecil kalender tanggal dan jarak antar tanggal. Test dan pemeriksaan visual tidak dijalankan untuk perubahan tampilan ini.


## 2026-11-27 — Latar tanggal tersedia

- Mengganti bintang pada kalender BEI EOD dengan latar bertema untuk tanggal yang memiliki data, serta menonjolkan tanggal terpilih. Test dan pemeriksaan visual belum dijalankan.


## 2026-11-27 — Konsistensi tinggi filter BEI EOD

- Menyamakan tinggi kolom pencarian kode saham, pemilih tanggal, tombol tampilkan dan refresh. Test dan pemeriksaan visual belum dijalankan.


## 2026-11-27 — Tinggi kontrol mengikuti pencarian

- Mengembalikan tinggi alami kolom pencarian dan menyesuaikan tinggi kontrol tanggal mengikuti ukuran teks dan padding yang sama. Pemeriksaan visual belum dilakukan.


## 2026-11-27 — Tampilan kolom tanggal

- Mengembalikan tampilan kolom tanggal dengan ikon kalender sambil mempertahankan penanda data pada kalender. Pemeriksaan visual belum dilakukan.


## 2026-11-27 — Riwayat BEI, kode bursa dan kalender

- Riwayat harga dapat membaca ringkasan BEI EOD yang diimpor; indikator tetap memakai histori provider dan tidak dihitung dari ringkasan BEI. Menghapus panel kode bursa tersimpan dan pesan awal sesuai permintaan.
- Menyeragamkan label dan kapitalisasi kolom kode bursa pada menu terkait. Kalender reusable dipakai di filter BEI EOD dan riwayat; penanda khusus sumber BEI EOD dan warna menggunakan token tema.
- Build frontend dan 9 test frontend lulus; database dibaca tanpa perubahan untuk memeriksa BBCA pada 25–26 November. Pemeriksaan visual dark/light dan interaksi belum dilakukan; kalender menu lain belum diseragamkan.


## 2026-11-27 — Pemilihan tanggal BEI EOD

- Memperbaiki kondisi tombol tanggal yang keliru dinonaktifkan ketika batas tanggal kosong. Build frontend dan pemeriksaan diff berhasil; interaksi browser belum diperiksa.


## 2026-11-27 — Keterangan filter riwayat

- Menghapus dua kalimat pengantar filter riwayat sesuai permintaan. Test dan pemeriksaan visual tidak dijalankan untuk perubahan teks ini.


## 2026-11-27 — Pembukaan dan perubahan riwayat

- Menambahkan pembukaan, penutupan dan keterangan naik/turun pada tabel riwayat; nilai yang tidak tersedia tidak diperkirakan.
- Build frontend dan pemeriksaan diff berhasil; test dan pemeriksaan visual belum dilakukan untuk perubahan ini.


## 2026-11-27 — Filter riwayat bulanan

- Filter riwayat default dan reset memakai tanggal 1 sampai akhir bulan berjalan berdasarkan waktu Jakarta, dengan BEI EOD sebagai sumber awal.
- Build frontend dan pemeriksaan diff berhasil; pemeriksaan visual belum dilakukan.


## 2026-11-27 — Tampilan perubahan harga

- Perubahan harga riwayat ditampilkan sebagai angka bertanda positif atau negatif dengan warna status, dan nol netral. Test serta pemeriksaan visual belum dijalankan.


## 2026-11-27 — Keterangan perubahan harga

- Mengembalikan keterangan Naik, Turun, atau Tetap pada perubahan harga sesuai permintaan. Test dan pemeriksaan visual tidak dijalankan.


## 2026-11-27 — Layout filter dan grafik riwayat

- Menempatkan filter riwayat di kiri dan grafik di kanan, bertumpuk pada layar kecil; tabel tetap di bawah. Kalender tidak lagi dibungkus label yang dapat mengganggu interaksi.
- Build frontend dan pemeriksaan diff berhasil; pemeriksaan visual belum dilakukan.


## 2026-11-27 — Perataan filter dan grafik

- Menyamakan perataan dan tinggi area filter dan kartu grafik riwayat; tampilan layar kecil tetap bertumpuk. Pemeriksaan visual belum dilakukan.


## 2026-11-27 — Perataan judul riwayat dan grafik

- Menempatkan judul riwayat di kartu filter agar sejajar dengan judul grafik di sebelah kanan. Pemeriksaan visual belum dilakukan.


## 2026-11-27 — Bingkai riwayat

- Menghapus kartu luar yang membungkus filter dan grafik riwayat, serta mempertahankan format tabelnya. Pemeriksaan visual belum dilakukan.


## 2026-11-27 — Perataan kartu riwayat

- Menghapus margin atas bawaan form agar tepi kartu filter dan grafik sejajar. Pemeriksaan visual belum dilakukan.


## 2026-11-27 — Ukuran teks filter tanggal

- Menyamakan ukuran dan ketebalan teks kolom tanggal dengan kolom filter riwayat lainnya. Pemeriksaan visual belum dilakukan.


## 2026-11-27 — Keterangan perubahan harga

- Meringkas keterangan perubahan harga pada tabel riwayat. Test dan pemeriksaan visual tidak dijalankan untuk perubahan teks ini.


## 2026-11-27 — Penutupan sebelumnya

- Mengganti kolom pembukaan riwayat menjadi penutupan sebelumnya, dihitung dari penutupan dikurangi selisih BEI bila tersedia; sumber lain tetap ditandai tidak tersedia.
- Build frontend dan 9 test BEI EOD berhasil; pemeriksaan visual belum dilakukan.


## 2026-11-27 — Tab Data Saham saat refresh

- Menyimpan tab Data Saham yang aktif pada sesi browser agar tetap terbuka setelah refresh.
- Build frontend dan pemeriksaan diff berhasil; interaksi browser belum diperiksa.


## 2026-11-27 — Standar pesan validasi form

- Menampilkan pesan validasi bahasa Indonesia sebagai teks kecil di bawah input browser dan dropdown wajib; pesan terkait dihubungkan ke field untuk aksesibilitas.
- Build frontend dan 11 test frontend lulus; tampilan dan interaksi seluruh form belum diperiksa melalui browser.


## 2026-11-27 — Kolom pembukaan riwayat

- Mengganti kolom penutupan sebelumnya menjadi pembukaan; nilai yang belum tersimpan ditampilkan tidak tersedia. Test dan pemeriksaan visual tidak dijalankan.


## 2026-11-27 — Acuan pembukaan riwayat

- Mengembalikan perhitungan penutupan dikurangi selisih BEI sebagai acuan penutupan sebelumnya, dengan keterangan pada judul kolom agar tidak disalahartikan sebagai harga pembukaan aktual. Test dan pemeriksaan visual belum dijalankan.


## 2026-11-27 — Penyimpanan workbook BEI

- Memindahkan 19 workbook dari Downloads ke data/import/bei-downloads sesuai permintaan, tanpa impor ulang. Workbook bernama 9 dan 10 November memiliki hash identik dan perlu diverifikasi sebelum dipakai sebagai data tanggal berbeda.


## 2026-11-27 — Koreksi workbook 10 November

- Mengganti workbook 10 November di folder data dengan unduhan baru; file lama disimpan sebagai duplikat 9 November. Perbandingan read-only menunjukkan 945/945 baris dan nilai yang disimpan cocok dengan workbook baru; tidak perlu impor ulang.


## 2026-11-27 — Salinan unduhan BEI

- Menghapus salinan 9 November dari Downloads setelah hash cocok dengan file di folder data proyek; file proyek dipertahankan.


## 2026-11-27 — Harga pembukaan BEI EOD

- Menambah migrasi 034 untuk Open Price, memperbarui importer dan API, serta mengisi hanya harga pembukaan kosong dari 19 workbook yang sesuai. Nilai nol dianggap tidak tersedia; data harga lain tetap dipertahankan.
- Backup development backups/pre_bei_open_20261127_052705.dump diverifikasi sebelum migrasi. Hasil: 11.488 harga terisi dari 18.063 baris; endpoint AADI 26 November mengembalikan 10450 sesuai Excel. Test backend terkait 12 lulus dan build frontend berhasil; pemeriksaan visual belum dilakukan.
- IHSG belum tersedia dalam workbook ringkasan saham dan belum ada penyimpanan nilai indeks yang terverifikasi; tidak dibuat angka sintetis.


## 2026-11-27 — Modal detail BEI EOD

- Merapikan modal detail dengan ringkasan penutupan dan selisih, kelompok harga dan aktivitas, serta layout layar kecil berbasis token tema.
- Build frontend dan 11 test frontend lulus; pemeriksaan visual dark/light dan responsif belum dilakukan.


## 2026-11-27 — Volume lot pada detail BEI EOD

- Modal detail menampilkan volume dalam lot (volume saham dibagi 100), tanpa mengubah data tersimpan. Build frontend berhasil; pemeriksaan visual belum dilakukan.


## 2026-11-27 — Panel IHSG dan ringkasan dashboard

- Menambahkan panel IHSG di samping grafik saham dengan status data belum tersedia dan tautan ringkasan indeks resmi. Menghapus teks tanggal dan instruksi geser pada ringkasan saham sesuai permintaan.
- Build frontend berhasil; data IHSG belum terhubung dan pemeriksaan visual belum dilakukan.


## 2026-11-27 — Pencarian saham dashboard

- Menyejajarkan pencarian kode bursa dengan judul ringkasan saham; pada layar kecil pencarian membungkus ke baris berikutnya. Pemeriksaan visual belum dilakukan.


## 2026-11-27 — Tombol cari dan posisi jumlah saham

- Menyeragamkan warna tombol pencarian menggunakan token tema dan memindahkan jumlah saham dimuat ke kiri pencarian dashboard. Build sebelum pemindahan posisi berhasil; pemeriksaan visual belum dilakukan.


## 2026-11-27 — Ringkasan dashboard

- Menghapus tampilan Daftar Pantauan dan Status Data dari dashboard tanpa menghapus data pengguna. Build frontend berhasil; pemeriksaan visual belum dilakukan.


## 2026-11-27 — Tabel BEI EOD dashboard

- Menyamakan kolom tabel dashboard dengan Data Saham, memakai 10 baris tanggal terbaru dan modal detail yang sama, serta menyediakan tautan ke data lengkap.
- Build frontend dan 11 test frontend lulus; pemeriksaan visual belum dilakukan.


## 2026-11-27 — Favorit pada dashboard

- Menambahkan tombol bintang di tabel Data Saham untuk mengelola favorit akun. Kartu saham dan tabel dashboard sekarang menggunakan favorit sesi aktif; kode yang belum memiliki data BEI terbaru tetap ditampilkan tanpa harga.
- Data favorit dimuat melalui endpoint terautentikasi yang sudah ada; saham berikutnya dimuat bertahap. Build frontend dan 12 test frontend lulus; pemeriksaan visual dan pengujian login langsung belum dilakukan.


## 2026-11-27 — Tombol favorit dan saran isian

- Memperkecil tombol favorit dan menonaktifkan autocomplete pada form serta input yang dirender aplikasi. Beberapa browser dapat mengabaikan pengaturan autocomplete.
- Build frontend dan pemeriksaan diff berhasil; pemeriksaan visual dan perilaku autofill browser belum dilakukan.


## 2026-11-27 — BEI EOD untuk Market Intelligence

- Menambahkan pembacaan ringkasan BEI EOD untuk pemilihan sumber sinyal dan cakupan harga, dengan batas waktu impor, minimal 50 observasi, serta pemeriksaan konflik sumber. Publikasi BEI hari ini menghasilkan 945 NO SIGNAL; data 19 tanggal belum memenuhi 50 observasi. Panel regime dan trading plan ATR belum memakai data BEI.
- Build frontend berhasil sebelum penyesuaian teks panel regime; sintaks Python dan diff frontend diperiksa. Test ditunda sesuai instruksi pengguna; pemeriksaan visual belum dilakukan.


## 2026-11-27 — Bantuan unduh BEI manual

- Menyiapkan launcher dan alat bantu di Downloads untuk membuka halaman BEI dan memeriksa nama file yang sudah ada di Downloads atau arsip proyek. Unduhan tetap manual; hari libur belum diketahui dan akses otomatis sebelumnya ditolak 403.
- Sintaks PowerShell diperiksa; test dan pemeriksaan visual ditunda. Tidak ada unduhan atau impor data dilakukan.


## 2026-11-27 — Skrip AutoHotkey unduh IDX

- Menyiapkan skrip AutoHotkey v2 dan panduan di Downloads untuk mengendalikan Chrome, kalibrasi posisi, memeriksa file stabil, melewati file hasil yang ada, dan mencatat status. Kegagalan meminta keputusan operator; tanggal libur dan isi file belum diverifikasi otomatis.
- Validasi sintaks AutoHotkey berhasil. Test unduh, isi workbook, STOP dan resume ditunda karena belum ada persetujuan eksplisit untuk test; belum ada klaim unduhan berhasil.


## 2026-11-27 — Aktivasi Chrome pada AutoHotkey IDX

- Memperbaiki deteksi jendela Chrome menggunakan WinGetList dan aktivasi sebelum kalibrasi atau klik. Tombol kalibrasi mengaktifkan Chrome dan meminta penempatan mouse sebelum F8/F9.
- Pemeriksaan sintaks AutoHotkey v2 /Validate berhasil; interaksi Chrome dan unduhan belum diuji.


## 2026-11-27 — Perulangan tanggal unduh IDX

- Mempertahankan format YYYYMMDD setelah penambahan tanggal di skrip AutoHotkey agar proses melanjutkan hari berikutnya setelah unduh atau melewati file.
- Validasi sintaks AutoHotkey berhasil; unduhan beberapa tanggal belum diuji sesuai aturan persetujuan test.


## 2026-11-27 — Pemeriksaan tanggal unduhan IDX

- Log dan nama unduhan menunjukkan tanggal 2 Januari berulang ketika tanggal lain diminta. Menghentikan skrip yang aktif; menambahkan pembacaan kembali kolom tanggal dan pemeriksaan tanggal nama file sebelum disalin. File duplikat tidak dihapus.
- Validasi sintaks AutoHotkey berhasil; perilaku halaman dan unduhan belum diuji, dan pemeriksaan kolom dapat berhenti jika browser tidak mendukung penyalinan.


## 2026-11-27 — Penanganan log unduhan IDX terkunci

- Skrip AutoHotkey membuat file log baru jika log utama tidak dapat ditulis, serta menampilkan lokasi log bila keduanya gagal. Penyebab kunci yang dilaporkan pengguna belum dapat dipastikan.
- Validasi sintaks AutoHotkey berhasil; skenario file terkunci belum diuji.


## 2026-11-27 — Panel histori IHSG

- Panel dashboard membaca histori ^JKSE yang tersimpan melalui endpoint harga, menampilkan penutupan, perubahan dari sumber yang sama, tanggal, waktu sumber dan impor; state kosong dan error tersedia. Tidak ada data indeks ^JKSE di database saat pemeriksaan sehingga nilainya belum tampil; sumber data indeks masih perlu ditentukan.
- Build frontend berhasil sebelum penyesuaian teks kosong; pemeriksaan diff berhasil dengan peringatan line ending pada file lain. Test dan pemeriksaan visual ditunda.


## 2026-11-27 — Referensi BEI di menu lain

- Market Intelligence memakai penutupan dan selisih BEI EOD untuk breadth historis, dengan cutoff waktu impor; SMA dan label regime tidak dipaksakan. Dropdown filter diberi ruang agar muncul di bawah kontrol.
- Portofolio dan Paper Trading dapat memuat referensi penutupan BEI untuk posisi; data tidak mengubah valuasi, transaksi, atau input order. Sumber, tanggal dan waktu impor ditampilkan; harga yang tidak ada tidak diisi.
- Build frontend, sintaks Python, dan pemeriksaan diff berhasil. Test ditunda sesuai instruksi pengguna; integrasi backend dan visual responsif/dark/light belum diperiksa.


## 2026-11-27 — Detail sinyal Market Intelligence

- Memindahkan detail sinyal ke baris penuh di bawah saham dan menetapkan lebar kolom agar tabel tetap stabil. Setiap baris dapat dibuka atau ditutup secara terpisah; scroll horizontal tersedia saat layar sempit.
- Build frontend dan pemeriksaan diff berhasil; test dan pemeriksaan visual responsif belum dilakukan.


## 2026-11-27 — Pagination sinyal Market Intelligence

- Menampilkan 10 sinyal per halaman dengan navigasi sebelumnya/berikutnya; seluruh baris dapat diklik untuk membuka alasan di bawahnya dan tombol alasan tetap dapat diakses melalui keyboard.
- Build frontend dan pemeriksaan diff berhasil. Test ditunda sesuai instruksi pengguna; pemeriksaan visual dan interaksi browser belum dilakukan.

## 2026-11-27 ? Audit pemetaan sumber data

- Menginventarisasi semua rute/menu, sumber, endpoint, tabel dan celah; hasil dalam DATA_SOURCE_MAPPING_AUDIT_2026-11-27.md. Mencatat konflik penggunaan BEI untuk sinyal serta keterbatasan izin Yahoo.
- POC read-only sekali untuk ^JKSE, BBCA.JK dan BBRI.JK: daily dan 5 menit tersedia dalam sampel setelah sesi; latency dan hak penggunaan tidak terbukti. Hasil disimpan di YAHOO_PROVIDER_POC_2026-11-27.json; tidak ada data provider dimasukkan ke database.
- Memperbaiki pemetaan ^JKSE pada adapter Yahoo tanpa mengaktifkan ingestion; test unit mock 3 lulus, build frontend berhasil. Suite penuh tidak dijalankan karena database test dinonaktifkan; QA browser belum dilakukan.

## 2026-11-27 ? Histori IHSG Yahoo untuk penggunaan pribadi

- Atas permintaan pengguna mengambil data Yahoo, mengimpor 240 bar ^JKSE dari 26 November 2025 hingga 26 November 2026 ke market_close sebagai historis; sumber yahoo.finance. Tidak ada pemanggilan terjadwal. Penanda source_timestamp tengah malam bukan waktu publikasi, dashboard menyebut waktu publikasi tidak tersedia.
- Mengizinkan ^JKSE khusus adapter Yahoo pada CLI dan mengecualikannya dari daftar/sumber saham serta snapshot screener; data BEI tetap terpisah. Dashboard memakai endpoint historis yang ada.
- Pemeriksaan read-only membuktikan 240 bar, harga terbaru 5242.171875 tanggal 26 November dan 0 snapshot screener untuk indeks. Build frontend, sintaks Python dan diff terkait berhasil; test otomatis dan pemeriksaan login/visual belum dijalankan. Ketentuan akses otomatis dan redistribusi Yahoo tetap perlu diperhatikan.

## 2026-11-27 — Grafik historis IHSG

- Menampilkan grafik penutupan hingga 100 sesi IHSG terbaru dari sumber yang sama pada panel dashboard; tanggal pasar, sumber dan waktu impor tetap ditampilkan sebagai data historis.
- Build frontend dan pemeriksaan diff berhasil. Test otomatis dan pemeriksaan visual/responsif belum dilakukan sesuai instruksi proyek.

## 2026-11-27 ? Daftar saham umum dashboard

- Mengganti daftar dan tabel favorit pada dashboard dengan ringkasan seluruh saham BEI EOD terbaru yang dimuat bertahap; pencarian memakai kode saham pada tanggal yang sama. Data favorit akun tidak dihapus.
- Data tetap historis; jalur quote tertunda Yahoo/realtime belum diimplementasikan. Build frontend dan pemeriksaan diff berhasil sebelum penambahan label tanggal terakhir; test otomatis serta pemeriksaan visual belum dilakukan.

## 2026-11-27 ? Dashboard saham Yahoo dan posisi IHSG

- Mengimpor histori Yahoo BBCA dan BBRI, masing-masing 240 bar sampai 26 November 2026, dan memperbarui snapshot sumber Yahoo. Dashboard membaca histori Yahoo tersimpan untuk kartu, tabel dan grafik saham; kode yang belum memiliki histori Yahoo ditandai tidak tersedia. Tidak ada data BEI yang ditimpa.
- Menukar posisi grafik IHSG dan saham; label historis, sumber, tanggal serta waktu impor tetap ditampilkan. Pembaruan Yahoo otomatis dan quote realtime belum tersedia.
- Build frontend dan pemeriksaan diff berhasil; pemeriksaan database read-only memverifikasi 240 bar per simbol. Test otomatis dan visual browser belum dilakukan.

## 2026-11-27 ? Filter rentang grafik dashboard

- Menambahkan pilihan hari ini, kemarin, 3, 7, 14 dan 30 hari kalender WIB pada grafik IHSG dan saham. Grafik memakai data penutupan historis yang tersedia dan menampilkan keadaan kosong jika tanggal tidak tersedia.
- Build frontend dan pemeriksaan diff berhasil; test dan pemeriksaan visual/responsif belum dilakukan.

## 2026-11-27 ? Filter terpisah per grafik

- Memindahkan filter waktu ke masing-masing grafik IHSG dan saham, dengan pilihan rentang yang dapat diatur secara terpisah menggunakan komponen bersama. Data tetap penutupan historis dalam hari kalender WIB.
- Build frontend dan pemeriksaan diff berhasil; test otomatis serta pemeriksaan visual belum dilakukan.

## 2026-11-27 ? Tampilan grafik harian dan perataan dashboard

- Menampilkan penutupan tunggal sebagai nilai bertanggal dengan penjelasan keterbatasan intraday; tombol rentang tidak lagi bergaris bawah. Menyamakan lebar panel dan menyelaraskan filter serta area grafik IHSG dan saham.
- Build frontend dan pemeriksaan diff berhasil; test otomatis dan pemeriksaan visual/responsif belum dilakukan.

## 2026-11-27 ? Tanggal dan grafik kosong dashboard

- Menampilkan tanggal WIB pada tombol Hari ini dan Kemarin; pada rentang tanpa data, bidang grafik tetap tampil dengan keterangan kosong tanpa membuat nilai harga.
- Build frontend dan pemeriksaan diff berhasil; test otomatis serta pemeriksaan visual belum dilakukan.

## 2026-11-27 ? Grafik untuk satu hari dan data kosong

- Mengembalikan satu penutupan harian sebagai satu titik grafik dengan keterangan bahwa data intraday belum ada. Rentang tanpa data memakai garis putus-putus sebagai penanda kosong tanpa nilai harga.
- Build frontend dan pemeriksaan diff berhasil; test otomatis dan pemeriksaan visual belum dilakukan.

## 2026-11-27 ? Riwayat 30 sesi hingga tanggal acuan

- Pilihan Hari ini dan Kemarin pada grafik menampilkan hingga 30 observasi penutupan terbaru sampai tanggal acuan, beserta tanggal data terakhir. Tidak ada interpolasi atau data intraday sintetis.
- Build frontend dan pemeriksaan diff berhasil; test otomatis dan pemeriksaan visual belum dilakukan.

## 2026-11-27 ? Acuan ringkasan IHSG

- Ringkasan penutupan dan perubahan IHSG mengikuti tanggal akhir filter grafik; tanggal sesi pembanding ditampilkan. Pilihan Hari ini/Kemarin tetap menampilkan hingga 30 observasi historis tersimpan.
- Dibandingkan secara read-only data Yahoo 26 November dan 25 November: selisih 44,558105 poin atau sekitar 0,86%. Build frontend dan pemeriksaan diff berhasil; test otomatis dan visual belum dilakukan.

## 2026-11-27 ? Hapus filter Kemarin

- Menghapus pilihan Kemarin dari filter grafik IHSG dan saham; histori tetap dipertahankan.
- Build frontend dan pemeriksaan diff berhasil; test otomatis dan pemeriksaan visual belum dilakukan.

## 2026-11-27 ? Acuan Hari ini pada grafik

- Filter Hari ini hanya menggunakan data tanggal kalender saat ini di WIB; ringkasan IHSG tidak memakai penutupan tanggal sebelumnya sebagai nilai hari ini. Jika data belum tersedia, grafik dan status kosong ditampilkan.
- Build frontend dan pemeriksaan diff berhasil; test otomatis serta pemeriksaan visual belum dilakukan.

## 2026-11-27 ? Grafik kosong tanpa garis putus-putus

- Menghapus garis putus-putus pada grafik kosong; keterangan data tidak tersedia tetap ditampilkan. Build, test dan pemeriksaan visual tidak dijalankan untuk perubahan tampilan kecil ini.

## 2026-11-27 ? Garis putus-putus grafik dashboard

- Menyembunyikan garis grid dan garis kursor putus-putus pada grafik IHSG dan saham di dashboard; titik dan tooltip data tetap tersedia. Grafik di menu lain tidak diubah.
- Build frontend dan pemeriksaan diff berhasil; pemeriksaan visual dan test otomatis belum dilakukan.

## 2026-11-27 ? Label Hari ini

- Menghapus tanggal dari teks tombol Hari ini pada kedua grafik tanpa mengubah rentang tanggal WIB. Build frontend dan pemeriksaan diff berhasil; test dan pemeriksaan visual belum dilakukan.

## 2026-11-27 ? Grafik dashboard hari ini

- Menjadikan Hari ini pilihan awal grafik IHSG dan saham serta menghapus garis pada bidang grafik kosong. Keterangan data kosong tetap tersedia.
- Build frontend dan pemeriksaan diff berhasil; test otomatis dan pemeriksaan visual belum dilakukan.

## 2026-11-27 ? Dashboard BEI dan grafik Api.co.id

- Mengembalikan daftar dan tabel BEI EOD terbaru untuk seluruh saham yang tersedia, dengan pemuatan bertahap dan pencarian pada tanggal yang sama. Grafik saham memakai seri historis api.co.id yang tersimpan saja; sumber, tanggal pasar dan waktu impor ditampilkan dan data hilang tidak diganti. Panel IHSG tetap terpisah.
- Tidak ada pengambilan provider atau perubahan data pada tugas ini. Build frontend dan pemeriksaan diff berhasil; test otomatis serta pemeriksaan visual belum dilakukan.

## 2026-11-27 ? Label ringkasan dashboard

- Menghapus label tanggal historis dari header ringkasan saham dashboard; informasi sumber dan tanggal tetap tersedia pada data/tabel. Build, test dan pemeriksaan visual tidak dijalankan untuk perubahan tampilan kecil.

## 2026-11-27 ? Tabel BEI pada dashboard

- Menghapus panel tabel Data saham BEI EOD dari dashboard; data yang tersimpan dan menu Data Saham tetap tersedia. Build, test, dan pemeriksaan visual tidak dijalankan untuk perubahan tampilan kecil.

## 2026-11-27 ? Panel sinyal dashboard

- Menghapus panel Sinyal emiten dan request ringkasan sinyal dari dashboard; data sinyal dan menu Market Intelligence tetap dipertahankan.
- Build frontend dan pemeriksaan diff berhasil; test otomatis serta pemeriksaan visual belum dilakukan.

## 2026-11-27 - Sinkronisasi IHSG Yahoo

- Mengimpor satu bar IHSG (^JKSE) tanggal 27 November 2026 dari Yahoo Finance ke data historis; penutupan 5338.457031, waktu pengambilan 19:30 WIB. Data berstatus historical dan bukan jaminan realtime.
- Sinkronisasi dijalankan satu kali secara manual; pembaruan harian otomatis belum diaktifkan. Tidak ada test yang dijalankan.

## 2026-11-28 - Alert impor data dashboard

- Dashboard memeriksa tanggal saham BEI EOD dan IHSG Yahoo secara terpisah untuk 30 hari kalender terakhir, setelah batas 17.30 WIB untuk hari berjalan. Menggunakan endpoint tersimpan dengan otorisasi yang sudah ada, tanpa memanggil provider atau mengubah database.
- Kalender 2026 dari Peng-00171/BEI.POP/09-2025 dan tanggal 2027 dari pengumuman BEI Peng-00169/BEI.POP/09-2026 beserta koreksi Peng-00171/BEI.POP/09-2026; lampiran 2027 tidak dapat diakses langsung (403), tanggal dicocokkan dengan publikasi IDXChannel. Perubahan libur harus diperbarui manual; tahun lain diberi status belum diperiksa.
- Keberadaan tanggal tidak membuktikan kelengkapan impor. Alert hanya tampil saat dashboard dibuka atau diperbarui, bukan notifikasi latar belakang. Build frontend dan git diff --check berhasil; test, pemeriksaan izin, dan pemeriksaan visual responsif belum dilakukan karena pengujian belum disetujui. Dokumen PROJECT_CONTEXT.md pada path yang diminta tidak ditemukan.

## 2026-11-28 - Badge alert impor dashboard

- Meringkas panel status impor menjadi badge di atas dashboard; warna merah menandakan data belum diimpor atau status belum pasti, dan badge dapat dibuka untuk melihat rincian tanggal serta memeriksa ulang. Logika pemeriksaan tidak diubah.
- Build frontend dan git diff --check berhasil. Test otomatis dan pemeriksaan visual responsif belum dilakukan karena pengujian belum disetujui.

## 2026-11-28 - Impor BEI EOD di Data Saham

- Menambahkan form validasi dan impor manual CSV/XLSX di menu Data Saham. Backend memerlukan sesi, origin yang diizinkan, dan permission role.manage; setiap baris baru disimpan secara atomik dan data yang sudah ada tidak ditimpa.
- Input dibatasi 5 MB dan 10.000 baris, satu tanggal serta kolom BEI utama. XLSX dengan rumus, makro, objek terbenam atau tautan eksternal ditolak; file tidak dieksekusi dan file sementara dihapus. Validasi format tidak membuktikan asal file. Tidak ada migrasi atau impor data otomatis.
- Build frontend, pemeriksaan sintaks Python dan git diff --check berhasil. Test otomatis, verifikasi permission terisolasi, dan pemeriksaan visual responsif belum dijalankan karena fase pengujian belum disetujui.

## 2026-11-28 - Tombol impor pada filter tanggal

- Memindahkan impor BEI EOD ke tombol sejajar dengan filter tanggal dan refresh; tanggal pilihan menjadi acuan validasi file dan tetap ditampilkan setelah impor. Tinggi tombol disamakan.
- Build frontend dan diff check dijalankan; test otomatis dan pemeriksaan visual responsif belum dilakukan karena pengujian belum disetujui.

## 2026-11-28 - Jarak tombol Data Saham

- Menyamakan jarak kontrol tanggal, tombol Import, dan refresh; mengubah teks tombol menjadi Import. Git diff --check berhasil. Build dan test tidak dijalankan untuk perubahan tampilan kecil; pemeriksaan visual belum dilakukan.

## 2026-11-28 - Diagnosa file impor BEI

- Memeriksa secara read-only file Ringkasan Saham-20261127.xlsx di Downloads: 945 baris saham, kolom kode/penutupan/volume/frekuensi tersedia, dan workbook tidak menunjukkan formula atau objek khusus. Penyebab error impor belum dipastikan; pesan frontend diperjelas untuk menampilkan rincian validasi dan status HTTP.
- Tidak ada impor atau penulisan database. Test tidak dijalankan sesuai instruksi pengguna.

## 2026-11-28 - Diagnosa HTTP 500 impor BEI

- Pemeriksaan baca-saja terhadap file Ringkasan Saham-20261127.xlsx menghasilkan 945 baris valid dan nol ditolak; kolom database open_price tersedia. Belum ada perubahan data dan sumber HTTP 500 belum diketahui.
- Menambahkan catatan jenis dan lokasi error di backend tanpa menyimpan isi file, cookie, atau kredensial. Sintaks Python dan diff check berhasil; test otomatis tidak dijalankan karena belum disetujui. Perlu hasil percobaan pengguna untuk diagnosis lanjutan.

## 2026-11-28 - Penugasan Super Admin lokal

- Atas permintaan pemilik akun, menambahkan role super_admin pada akun lokal yang dimaksud tanpa menghapus role user. Perubahan dicatat dalam role_audit sebagai operasi lokal dengan actor kosong; izin role.manage telah diperiksa. Tidak ada test yang dijalankan.

## 2026-11-28 - Penambahan role Admin dan Analyst

- Atas permintaan pemilik akun, menambahkan role admin dan analyst pada akun lokal yang sama. Role user dan super_admin tetap ada; perubahan dicatat di role_audit sebagai operasi lokal dengan actor kosong. Tidak ada test yang dijalankan.

## 2026-11-28 - Tampilan sesuai permission dan hasil impor

- Menyamakan daftar permission untuk menu dan akses halaman; menyembunyikan tombol import, favorit, notifikasi, pengaturan, dan aksi penulisan portofolio/paper ketika izin terkait tidak tersedia. Backend tetap memeriksa izin secara mandiri.
- Merapikan rincian tanggal dan jumlah baris valid/ditolak pada preview impor serta tombol simpan. Build dan diff check frontend diperiksa; test otomatis, pengujian kombinasi permission dan tampilan responsif ditunda sesuai instruksi pengguna.

## 2026-11-28 - Tutup pesan import

- Menambahkan tombol tutup pada hasil pemeriksaan, kesalahan, dan konfirmasi import tanpa perlu memuat ulang halaman. Diff check diperiksa; build dan test tidak dijalankan untuk perubahan tampilan kecil ini.

## 2026-11-28 - Validasi tanggal dalam file BEI

- Preview dan penyimpanan import menu Data Saham kini memerlukan tanggal pilihan yang sama dengan tanggal terbaru pada kolom Tanggal Perdagangan Terakhir di file; tanggal emiten yang lebih lama diperbolehkan. File tanpa kolom atau tanggal yang dapat diverifikasi ditolak. Validasi ini tidak membuktikan keaslian file atau tanggal ekspor yang terpisah.
- Menambahkan aturan kontrak endpoint pada dokumentasi. Data lama tidak diubah. Sintaks Python dan diff check berhasil; test otomatis tidak dijalankan karena belum disetujui.

## 2026-11-28 - Tampilan Riwayat dan Analisis

- Merapikan hierarki dan jarak filter, panel grafik, tabel riwayat, serta tampilan layar kecil di tab Data Saham. Warna mengikuti token tema dan scroll tabel tetap berada di dalam panel; logika data dan analisis tidak diubah.
- Build frontend dan diff check diperiksa. Test otomatis dan pemeriksaan visual lintas ukuran layar belum dilakukan sesuai instruksi pengguna.

## 2026-11-28 - Tampilan awal riwayat saham

- Memadatkan filter awal pada layar lebar agar filter dan area grafik lebih mudah terlihat dalam satu layar. Tabel hanya muncul setelah filter menghasilkan data dan memiliki scroll internal dengan header tetap terlihat.
- Build frontend dan diff check diperiksa; test otomatis serta pemeriksaan visual lintas ukuran layar belum dilakukan karena pengujian belum disetujui.

## 2026-11-28 - Urutan filter riwayat

- Menyusun kode saham dan sumber pada baris pertama, serta tanggal awal dan akhir pada baris kedua untuk layar lebar. Layar kecil tetap menumpuk kontrol agar tidak meluap. Diff check diperiksa; build, test, dan pemeriksaan visual tidak dijalankan untuk perubahan tampilan kecil.

## 2026-11-28 - Pertahankan dua baris filter

- Memperbaiki prioritas CSS agar filter tetap dua kolom pada layar di atas 600px; kode dan sumber di baris pertama, kedua tanggal di baris kedua. Diff check diperiksa; build, test dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Ukuran field sumber riwayat

- Menyamakan tinggi, padding, sudut dan teks field sumber dengan kode dan tanggal pada filter riwayat saja. Diff check diperiksa; build, test dan pemeriksaan visual belum dijalankan.

## 2026-11-28 - Kembalikan ukuran field

- Mengembalikan ukuran field filter riwayat ke kondisi sebelum penyeragaman terakhir atas permintaan pengguna. Diff check diperiksa; build, test dan pemeriksaan visual tidak dijalankan.

## 2026-11-28 - Ukuran sumber mengikuti kode bursa

- Menyesuaikan ukuran dropdown sumber dengan field kode bursa tanpa mengubah field tanggal. Diff check diperiksa; build, test dan pemeriksaan visual belum dijalankan.

## 2026-11-28 - Larangan import BEI pada akhir pekan

- Menu Data Saham memberi keterangan hari libur sebelum pemilihan file untuk tanggal Sabtu/Minggu. Backend dan CLI menolak import BEI EOD dengan tanggal pasar akhir pekan, termasuk ketika request dikirim langsung. Data yang tersimpan tidak diubah dan tanggal lama tetap dapat dilihat.
- Libur bursa pada hari kerja belum diblokir oleh validasi ini. Build frontend, pemeriksaan sintaks Python dan diff check berhasil; test otomatis dan pemeriksaan visual belum dijalankan karena belum disetujui.

## 2026-11-28 - Dropdown sumber riwayat

- Memisahkan dropdown sumber dari elemen label yang meneruskan klik kembali ke tombol dropdown setelah pilihan dipilih; label aksesibilitas tetap tersedia. Diff check diperiksa; build, test dan pemeriksaan visual belum dijalankan.

## 2026-11-28 - Penggantian data BEI EOD dari file unduhan

- Atas permintaan pengguna, memvalidasi 218 file di data/import/bei-downloads berdasarkan tanggal perdagangan terakhir, memeriksa baris dan duplikat, lalu mengganti isi bei_eod_summary dalam satu transaksi. Hasil setelah commit: 209184 baris, 218 tanggal, 2026-01-02 sampai 2026-11-27, tanpa tanggal akhir pekan.
- Cadangan tabel sebelumnya (19008 baris) tersimpan di backups/bei_before_reload_20261128_150904.csv; skrip operasi dan staging tersimpan di folder backups. Tidak ada tabel lain yang di-truncate. Ditambahkan dukungan format bulan Agt pada parser tanggal. Test otomatis tidak dijalankan sesuai instruksi.

## 2026-11-28 - Badge status impor dashboard

- Menyembunyikan badge saat data impor tersedia; peringatan data yang belum diimpor atau status belum pasti tetap muncul. Diff check diperiksa; build, test, dan pemeriksaan visual belum dijalankan.

## 2026-11-28 - Grafik saham dashboard memakai BEI EOD

- Mengganti sumber grafik saham yang dipilih di dashboard dari api.co.id menjadi riwayat penutupan BEI EOD yang sudah tersimpan, termasuk label, status kosong, tanggal pasar dan waktu impor. Grafik IHSG tetap terpisah.
- Build frontend dan diff check diperiksa; test otomatis dan pemeriksaan visual belum dijalankan karena belum disetujui.

## 2026-11-28 - Format angka grafik

- Memformat nilai tooltip dan label akhir grafik dengan pemisah angka Indonesia serta maksimal dua desimal. Data sumber tetap tidak berubah. Diff check diperiksa; build, test dan pemeriksaan visual belum dijalankan.

## 2026-11-28 - Posisi waktu pembaruan dashboard

- Memindahkan waktu pembaruan halaman ke samping tombol Perbarui dan menghapus ikon tombol; penataan dapat membungkus pada layar kecil. Build dan diff check diperiksa; test otomatis dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Stabilitas hasil pencarian saham dashboard

- Menonaktifkan scroll horizontal dan pergeseran hover pada ticker ketika hanya satu saham tampil dan tidak ada halaman berikutnya. Diff check diperiksa; build, test, dan pemeriksaan visual belum dijalankan.

## 2026-11-28 - Nilai dan warna grafik dashboard

- Menampilkan nilai terakhir yang tersedia dalam rentang grafik IHSG dan BEI EOD di samping filter. Warna nilai dan grafik mengikuti perbandingan dengan penutupan sebelumnya yang tersimpan; ditampilkan netral saat pembanding belum tersedia dan tanpa angka ketika rentang kosong.
- Build frontend dan diff check diperiksa; test otomatis serta pemeriksaan visual dark/light dan responsif belum dilakukan karena pengujian belum disetujui.

## 2026-11-28 - Indikator perubahan IHSG

- Menghapus teks Naik/Turun pada nilai grafik dan memindahkan angka perubahan IHSG bertanda ke samping filter; tanggal pembanding tetap dijelaskan. Diff check diperiksa; build, test, dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Ringkasan teks panel IHSG

- Menghapus teks pembanding, historis/sumber, dan waktu impor yang diminta dari bawah grafik IHSG. Data sumber dan timestamp tetap tersimpan; diff check diperiksa, build dan test belum dijalankan.

## 2026-11-28 - Label tanggal grafik IHSG

- Menyembunyikan angka harga di samping tanggal akhir grafik IHSG; tanggal dan nilai utama tetap ada. Diff check diperiksa; build, test, dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Label filter grafik

- Menghapus teks Hari kalender WIB dari komponen filter grafik; perhitungan tanggal tetap sama. Diff check diperiksa; build, test, dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Sumber dan tautan grafik dashboard

- Menampilkan sumber historis aktual pada IHSG, meringkas sumber BEI EOD tanpa tanggal pasar dan waktu impor, serta menambahkan tautan ringkasan indeks BEI pada panel saham dengan ukuran mengikuti panel IHSG. Data provenance tetap tersedia di backend.
- Build frontend dan diff check diperiksa; test otomatis dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Judul grafik saham

- Mengubah judul grafik saham BEI EOD menjadi huruf kapital. Diff check diperiksa; build dan test tidak dijalankan untuk perubahan teks kecil.

## 2026-11-28 - Keterangan grafik saham

- Menghapus frasa bukan harga realtime dari deskripsi grafik sesuai permintaan; data tetap ditandai historis. Diff check diperiksa; build dan test tidak dijalankan untuk perubahan teks kecil.

## 2026-11-28 - Tanda baca keterangan grafik

- Menghapus titik di akhir keterangan grafik saham. Build dan test tidak dijalankan untuk perubahan teks kecil.

## 2026-11-28 - Perataan grafik dan tautan saham

- Menyamakan ruang filter, grafik, dan posisi keterangan pada panel IHSG dan BEI EOD. Tautan grafik saham membuka Data Saham dengan kode dan tanggal titik terakhir pada rentang terpilih; jika rentang kosong, memakai tanggal BEI terbaru yang tersimpan.
- Build frontend dan diff check diperiksa; test otomatis dan pemeriksaan visual responsif belum dilakukan karena pengujian belum disetujui.

## 2026-11-28 - Cegah pemuatan ulang grafik berulang

- Mengabaikan klik berulang pada saham yang sama saat grafik memuat atau sudah selesai; saham lain tetap dapat dipilih, tombol Perbarui tetap memuat ulang, dan pemilihan ulang setelah error dapat mencoba kembali. Status pilihan ditambahkan untuk aksesibilitas.
- Build dan diff check frontend diperiksa; test otomatis dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Loading bar grafik dashboard

- Menambahkan indikator loading di tengah area grafik IHSG dan saham saat data dimuat, tanpa menampilkan persentase palsu. Mendukung preferensi pengurangan animasi dan status aksesibilitas. Build dan diff check diperiksa; test otomatis dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Tautan sumber ringkasan saham BEI

- Mengarahkan tautan grafik saham ke halaman Ringkasan Saham resmi BEI di tab baru, bukan menu Data Saham internal. Pemilihan tanggal/kode pada situs BEI tidak diatur otomatis. Diff check diperiksa; build, test dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Label sumber saat mengganti saham

- Menjaga label sumber BEI EOD tetap terlihat ketika grafik berpindah saham dan sedang memuat. Diff check diperiksa; build, test dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Stabilitas area grafik saham

- Menyamakan ruang dan posisi loading, pesan kosong, error, serta grafik saham; ruang keterangan disiapkan agar bagian sumber tidak meloncat saat saham diganti. Build dan diff check diperiksa; test otomatis dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Animasi grafik dashboard

- Menambahkan animasi gambar garis saat grafik IHSG atau BEI EOD muncul dan saat periode atau saham berubah, tanpa mengubah data. Animasi dinonaktifkan untuk preferensi reduced motion. Build frontend dan diff check diperiksa; test otomatis dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Animasi ringkasan saham

- Menambahkan animasi kemunculan kartu dan menggambar ulang garis mini ketika saham dipilih, termasuk saat harga tetap. Nilai tidak dianimasikan sebagai data baru; preferensi reduced motion dihormati. Build dan diff check diperiksa; test otomatis dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Animasi berjalan ringkasan saham

- Mengganti animasi mini chart menjadi sorotan yang berjalan berulang pada garis penutupan yang ada. Mempertahankan elemen grafik mini saat saham dipilih agar animasi kartu lain tidak dimulai ulang. Angka tetap historis dan tidak ada harga baru buatan; reduced motion tetap didukung. Build dan diff check diperiksa; test dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Animasi ringkasan historis

- Mengganti sorotan grafik mini yang terus bergerak menjadi animasi gambar sekali saat kartu muncul, lalu grafik diam; kartu lain tidak dibuat ulang ketika memilih saham. Reduced motion tetap didukung. Build dan diff check diperiksa; test dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Gelombang dekoratif ringkasan saham

- Menambahkan gelombang dekoratif berulang pada kartu ringkasan, terpisah dari garis harga historis. Elemen kartu tetap dipertahankan saat pilihan saham berubah; reduced motion didukung. Build dan diff check diperiksa; test dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Gelombang berkelanjutan pada grafik mini

- Memindahkan gelombang dekoratif berulang ke area grafik mini agar terlihat jelas dan tetap berjalan saat saham dipilih; garis data historis tetap terpisah. Preferensi reduced motion tetap didukung. Build dan diff check diperiksa; test dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Kembalikan garis ringkasan saham

- Menghapus gelombang dekoratif dan animasi garis mini; menampilkan kembali garis penutupan utuh tanpa perubahan data. Diff check diperiksa; build, test dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Label kartu ringkasan saham

- Menghapus label Sebelumnya ke penutupan pada kartu BEI EOD. Diff check diperiksa; build dan test tidak dijalankan untuk perubahan teks kecil.

## 2026-11-28 - Keterangan ringkasan saham

- Mengganti keterangan grafik mini BEI EOD menjadi Perubahan harian. Diff check diperiksa; build dan test tidak dijalankan untuk perubahan teks kecil.

## 2026-11-28 - Warna grafik saham BEI

- Warna grafik dan angka saham BEI kini memprioritaskan perubahan harian yang dilaporkan pada baris BEI untuk tanggal grafik; bila perubahan tidak tersedia, pembanding historis digunakan jika tersedia. Penurunan merah, kenaikan hijau, dan tanpa perubahan/pembanding netral. Build dan diff check diperiksa; test otomatis dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Warna grafik sesuai rentang

- Warna dan indikator IHSG/BEI pada filter 3, 7, 14, dan 30 hari dihitung dari titik pertama hingga terakhir yang tersedia di rentang kalender terpilih. Rentang dengan kurang dari dua titik bersifat netral; filter Hari ini tetap memakai pembanding penutupan sebelumnya. Build dan diff check diperiksa; test dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Nilai awal dan akhir grafik BEI

- Menampilkan harga titik pertama dan terakhir yang benar-benar digambar pada grafik saham BEI untuk memperjelas pembanding warna periode. Grafik IHSG mempertahankan label tanggal sesuai permintaan sebelumnya. Build dan diff check diperiksa; test otomatis dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Rentang grafik mengikuti impor BEI terbaru

- Filter grafik saham BEI EOD menggunakan tanggal impor BEI terbaru sebagai akhir rentang hari kalender. Tombol Hari ini pada grafik BEI diganti menjadi Terbaru karena tanggal data bisa bukan hari ini; grafik IHSG tetap memakai tanggal kalender saat ini. Tidak membuat data saat tanggal tidak tersedia.
- Build dan diff check frontend diperiksa; test otomatis dan pemeriksaan visual belum dilakukan karena pengujian belum disetujui.

## 2026-11-28 - Filter grafik berdasarkan tanggal data bursa

- Filter saham BEI kini memilih 3, 7, 14, atau 30 tanggal perdagangan terbaru yang terimpor hingga tanggal BEI terakhir, bukan hari kalender. Jika sebagian data saham atau tanggal bursa kurang, keterangan ditampilkan. Filter IHSG menggunakan sejumlah tanggal penutupan IHSG yang tersimpan; tombol Terbaru tidak diklaim sebagai realtime.
- Pemeriksaan database read-only: ABMM 14 tanggal mulai 2026-11-10 sampai 2026-11-27. Build dan diff check diperiksa; test otomatis serta pemeriksaan visual belum dijalankan.

## 2026-11-28 - Grafik Terbaru dua penutupan

- Filter Terbaru IHSG dan BEI menampilkan dua penutupan terakhir yang tersimpan jika tersedia; perubahan dan warna mengikuti titik yang tergambar. Jika hanya satu data tersedia, tetap satu titik tanpa membuat harga atau data intraday. Tanggal acuan saham tetap tanggal BEI terbaru. Build dan diff check diperiksa; test otomatis dan pemeriksaan visual belum dilakukan.

## 2026-11-28 - Posisi ikon sumber di Data Saham

- Menyamakan bidang posisi ikon panah sumber dengan ikon filter tanggal di halaman Data Saham, tanpa mengubah BaseSelect global. Diff check diperiksa; build, test, dan pemeriksaan visual belum dilakukan.


## 2026-11-28 - Sumber saham BEI saja dan Yahoo khusus IHSG

- Sesuai instruksi pengguna, menghapus 240 bar API.co.id, 480 bar saham Yahoo, serta 3 snapshot indikator. Backup pra-penghapusan: `backups/retired_sources_20261128_111436.json`; file dibaca ulang sebelum DELETE, penghapusan dalam satu transaksi. Menjaga 209184 bar BEI dan 241 bar IHSG; ledger dan data akun tidak disentuh.
- Migrasi `035_bei_source_policy` diterapkan setelah cleanup: menghapus tabel kosong `user_market_provider_preference` dan menambahkan constraint harga eksternal khusus Yahoo ^JKSE. Downgrade memulihkan struktur preferensi, bukan data yang dihapus; pemulihan observasi perlu backup terpisah. Tabel bersama tidak dijatuhkan.
- API.co.id ditolak sebelum request/kuota; Yahoo hanya menerima IHSG. CLI default Yahoo dan menolak simbol selain ^JKSE. Field pengaturan lama dipertahankan sebagai respons kompatibilitas yang nonaktif; tidak dapat mengaktifkan provider kembali.
- Menghapus opsi provider saham, menu Perbandingan Sumber, dan state provider frontend. Sumber harga saham discovery/status menggunakan BEI. Form backtest baru diganti status belum tersedia; riwayat tetap ada karena engine belum dimigrasikan.
- Screener BEI baru memakai endpoint terpisah dengan otorisasi/origin yang sama: filter harga, perubahan harian, nilai transaksi, frekuensi, volume relatif dan tren/breakout penutupan 20 sesi. Query dibatasi 21 tanggal impor; tidak mencampur data, mengarang histori atau menghitung indikator OHLC. Endpoint screener lama 410. Detail kontrak dan rumus pada `docs/bei-eod-summary.md`.
- Validasi: build frontend berhasil sebelum penyesuaian terakhir (diulang pada akhir pekerjaan), compile Python berhasil, inspeksi database read-only membuktikan revision 035, jumlah BEI/IHSG tetap, snapshot kosong dan tabel preferensi lama terhapus. Test otomatis, endpoint integration, pengujian permission dan browser dark/light/responsif tidak dijalankan karena fase test belum disetujui. File PROJECT_CONTEXT.md tidak ditemukan pada direktori acuan; memakai README dan dokumen sumber lokal yang tersedia. Tidak menambahkan dependency.

- Menghapus pilihan sumber saham dari Pengaturan Sumber, Data Saham, state Pinia, serta menu/route Perbandingan Sumber. Adapter API.co.id menolak pemanggilan dan adapter Yahoo menolak simbol selain ^JKSE. Discovery sumber harga kini membaca BEI; status impor pasar juga membaca BEI.
- Screener BEI baru memisahkan query repository dari endpoint/model dan menyediakan pagination 50 saham, filter harga/perubahan/nilai/frekuensi/rasio volume, return dan breakout penutupan 20 sesi. SQL hanya membaca 21 tanggal BEI hingga tanggal pilihan, tanpa ML/provider atau harga buatan; bukan snapshot indikator OHLC. Riwayat kurang menghasilkan NULL dan tidak lolos filter yang memerlukan metrik tersebut.
- Form backtest baru ditangguhkan dengan keterangan karena engine lama belum disesuaikan; riwayat tetap dapat diakses. Engine valuasi/paper/backtest tidak diam-diam diarahkan ke input eksekusi baru. Endpoint screener lama menjadi 410 setelah pemeriksaan origin/sesi/permission; field respons pengaturan lama dipertahankan sebagai kompatibilitas tetap tanpa opsi aktivasi.
- Validasi: compileall Python dan diff check berhasil; SQL EXPLAIN read-only diterima PostgreSQL (29 node rencana). Build frontend berhasil sebelum penyesuaian akhir state loading; build akhir dicatat berikutnya. Tidak menjalankan test otomatis karena pengguna mensyaratkan persetujuan eksplisit. Browser/mobile/tablet/dark/light dan integrasi endpoint belum diuji. Folder acuan ../idx-stock-analyzer-codex tidak tersedia, sehingga memakai dokumentasi repo backend yang ada.

- Build akhir frontend berhasil (1829 modul, 11,72 detik). Sintaks repository screener terpisah juga diperiksa dengan compileall. Tidak menjalankan automated test maupun browser QA.


## 2026-11-28 - Filter riwayat harga mendatar

- Mengubah layout tab Riwayat & Analisis di Data Saham menjadi kartu filter selebar konten, dengan grafik di bawahnya. Kode saham, tanggal awal/akhir, dan tombol sejajar pada desktop; tablet dua kolom dan mobile satu kolom. Sumber BEI dipindahkan ke keterangan kartu agar tidak mengambil kolom filter.
- Perubahan terbatas pada layout `src/pages/Stocks.vue`, tanpa mengubah pengambilan data/perhitungan. Test otomatis dan pemeriksaan visual responsif/dark-light belum dijalankan karena fase pengujian belum disetujui; hasil build dan diff check dicatat setelah validasi.
- Validasi akhir: build frontend berhasil dan `git diff --check` berhasil (peringatan line ending berasal dari file lain yang sudah berubah). Test otomatis dan pemeriksaan browser tidak dijalankan.


## 2026-11-28 - Grafik riwayat harga lebih ringkas

- Membatasi grafik riwayat Data Saham ke lebar 600px, rata tengah dan tetap mengikuti lebar layar kecil; SVG mempertahankan proporsi dengan tinggi sekitar 240px pada lebar maksimal. Kartu grafik tetap di bawah filter. Perubahan scoped di Stocks.vue tanpa mengubah grafik halaman lain.
- Diff check diperiksa; build, test otomatis, dan pemeriksaan visual tidak dijalankan untuk perubahan CSS kecil ini.


## 2026-11-28 - Tinggi tombol filter riwayat

- Menyamakan tinggi tombol Terapkan filter dan Reset dengan pemilih tanggal pada kartu riwayat Data Saham menjadi 38px menggunakan aturan scoped bersama dan border-box.
- Diff check diperiksa; build, test otomatis dan pemeriksaan visual tidak dijalankan untuk perubahan CSS kecil.


## 2026-11-28 - Koreksi ukuran tombol filter

- Mengembalikan tinggi alami field tanggal dengan menghapus override 38px. Tombol Terapkan filter dan Reset mengikuti typography filter yang sama, padding vertikal 8px dan border 1px; menghapus minimum tinggi tombol agar tombol yang memendek mengikuti field, bukan field diperbesar.
- Diff check diperiksa; build, test dan pemeriksaan visual belum dijalankan untuk koreksi CSS kecil.


## 2026-11-28 - Tinggi tombol mengikuti ikon tanggal

- Memperbaiki tombol filter yang lebih pendek: minimum tinggi tombol dihitung dari maksimum tinggi baris/ikon kalender 15px, ditambah padding vertikal 16px dan border 2px. Field tanggal tetap memakai tinggi alaminya tanpa override. Tinggi minimal hasil rumus 33px; bisa mengikuti line-height font yang lebih tinggi.
- Diff check diperiksa; build, test dan pengukuran browser tidak dijalankan.


## 2026-11-28 - Global control sizing via Tailwind

- At user request, installed local Tailwind v4 and Vite integration (development dependencies; 18 packages added, no CDN). Added the framework theme/utilities entry and centralized global field/button sizing in App.vue using literal Tailwind descendant utilities with `px-3 py-2` and important modifiers to override legacy scoped padding.
- Regular fields/buttons use 8px vertical / 12px horizontal padding; single-line controls share a content/icon-aware minimum height and auto height. Icon-only buttons, calendar cells/navigation, overlays and non-text inputs preserve their specialized geometry. Removed local sizing overrides from Stocks.vue. Legacy page layout CSS remains; this work concerns global control sizing.
- Updated FRONTEND_ARCHITECTURE.md with conventions and dependency benefit/cost. npm install completed with 0 reported vulnerabilities. No automated tests or browser/responsive/theme checks run because test approval remains outstanding; build and diff verification are recorded after completion below.

- Validasi akhir: build frontend berhasil (1830 modul); diff check frontend/backend berhasil. Styling halaman masih CSS lama; Tailwind saat ini hanya menangani ukuran kontrol global. Migrasi seluruh styling belum dilakukan.


## 2026-11-28 - Migrasi seluruh deklarasi stylesheet ke Tailwind

- Menindaklanjuti permintaan pengguna agar seluruh styling memakai Tailwind tanpa mengubah tampilan: mengonversi 2934 deklarasi pada main.css dan 17 file Vue yang memiliki style lokal ke utility Tailwind melalui @apply; setiap stylesheet mereferensikan entry Tailwind lokal. Selector/scoping, breakpoint, nilai asli, dan urutan deklarasi dipertahankan. Ini menggunakan Tailwind @apply pada selector lama, bukan memindahkan seluruh selector ke atribut class template.
- Token tema dan keyframes tetap dipertahankan. Percobaan build pertama menolak @apply di keyframes; keyframes dikembalikan utuh lalu build diperbaiki. Named utility yang menghasilkan property berbeda dari sumber diganti arbitrary-property utility agar tidak terjadi perubahan nilai. Backup kode styling sebelum konversi tersedia di backups/tailwind_styles_before_migration_20261128.json.
- Validasi statis: kompilasi pembanding atas 18 stylesheet menunjukkan 949 aturan setara setelah normalisasi penggabungan selector berdampingan dan duplikat keyframes identik. Tidak tersisa deklarasi presentasi biasa di luar custom-property token dan keyframes pada stylesheet yang dimigrasikan. Ini bukan bukti kesetaraan visual browser.
- Build akhir frontend berhasil (1830 modul, 10,91 detik). Diff check diperiksa. Test otomatis, pemeriksaan visual mobile/tablet/desktop, dark/light dan integrasi browser belum dijalankan karena pengujian memerlukan persetujuan. Tidak ada perubahan backend runtime/database atau logika bisnis pada migrasi styling ini. FRONTEND_ARCHITECTURE.md diperbarui.


## 2026-11-28 - Perapian Fundamental dan judul Data Saham

- Mempertahankan menu Fundamental sesuai permintaan perbaikan menu/tabel. Memisahkan kartu status data, filter, ringkasan, skor jika tersedia, dan tabel riwayat. Filter nonaktif ketika belum ada laporan; kosong, loading, error/retry serta permission denied ditangani terpisah. Tidak menampilkan nilai buatan atau menganggap BEI EOD berisi data laporan keuangan.
- Menambahkan FundamentalMetricTable reusable, composable useFundamentals untuk orkestrasi service/state, serta helper format angka desimal dan waktu WIB/tautan sumber. Tabel menyediakan header semantik, perataan angka, format Indonesia dan overflow internal. Pagination hanya memuat riwayat; retry mempertahankan filter yang telah diterapkan. Styling perubahan baru langsung menggunakan class Tailwind dan design token.
- Menindaklanjuti instruksi tambahan: menghapus teks Riwayat berasal dari ringkasan perdagangan BEI yang diimpor dari Data Saham dan menggunakan heading reusable yang sama pada judul bagian BEI EOD seperti kartu Riwayat & Analisis, dengan margin bawah disesuaikan melalui Tailwind.
- File utama: frontend src/pages/Fundamental.vue, src/components/fundamental/FundamentalMetricTable.vue, src/composables/useFundamentals.js, src/shared/fundamental.js, src/pages/Stocks.vue. Dokumentasi FUNDAMENTAL_IMPORT.md diperbarui. Tidak mengubah kontrak API, database, permission, atau perhitungan fundamental backend.
- Validasi: build frontend berhasil (1833 modul, 10,69 detik), node --check pada kedua modul JavaScript baru berhasil, diff check berhasil. Sesudah build hanya import Vue yang tidak digunakan dihapus. Test otomatis dan pemeriksaan browser/responsif/dark-light belum dijalankan karena pengujian belum disetujui.

## 2026-11-28 - Tampilan filter Data Saham

- Menyamakan padding dan bentuk kartu filter Riwayat dan Analisis dengan panel BEI EOD, serta warna label FILTER DATA dan DATA BURSA EFEK INDONESIA dengan MARKET DATA menggunakan token tema.
- Build frontend berhasil. Test otomatis ditunda sesuai aturan proyek; pemeriksaan visual, responsif dan tema belum dilakukan.


## 2026-11-28 - Keterangan riwayat harga

- Menghapus frasa bukan harga realtime dari catatan tabel Riwayat dan Analisis sesuai permintaan pengguna. Keterangan data historis dan arti perubahan tetap tersedia.
- Perubahan teks saja; test, build dan pemeriksaan visual tidak dijalankan.


## 2026-11-28 - Penggantian catatan riwayat

- Mengganti seluruh catatan tabel Riwayat dan Analisis menjadi Ringkasan pergerakan harga saham pada periode yang dipilih.
- Perubahan teks saja; test, build dan pemeriksaan visual tidak dijalankan.


## 2026-11-28 - Perbaikan halaman Fundamental kosong

- Memulihkan import computed dari Vue yang dipakai emptyMessage di Fundamental.vue; import yang hilang menyebabkan setup gagal dan halaman kosong.
- Build frontend berhasil; diff check diperiksa. Test otomatis dan pemeriksaan browser belum dijalankan.


## 2026-11-28 - Penyamaan layout Fundamental dan Data Saham

- Memakai class bersama market-data-page pada kedua halaman untuk lebar maksimum, padding luar, jarak judul/kartu, padding kartu 14px, radius 8px dan warna judul/label berbasis token. Fundamental mengikuti acuan Data Saham.
- Build frontend dan diff check diperiksa. Test otomatis serta pemeriksaan browser/responsif/tema belum dilakukan.


## 2026-11-28 - Label judul menu

- Menambahkan label eyebrow pada Screener, Sumber Data dan halaman informasi sumber saham. Menu lainnya sudah memiliki label dengan gaya hijau bersama.
- Perubahan markup teks; test, build dan pemeriksaan visual belum dijalankan.


## 2026-11-28 - Label Screener

- Mengganti label judul Screener menjadi STOCK SCREENER. Perubahan teks saja; test/build tidak dijalankan.


## 2026-11-28 - Teks filter Screener

- Mengganti Saring menjadi Filter pada pengantar Screener dan menghapus judul Filter saham sesuai permintaan pengguna.
- Diff check diperiksa; test/build dan pemeriksaan visual tidak dijalankan untuk perubahan teks.


## 2026-11-28 - Posisi kalender Screener

- Meratakan popup tanggal Screener ke sisi kiri field agar melebar ke kanan dan tidak masuk area sidebar ketika field sempit.
- Build berhasil; diff check diperiksa. Test otomatis dan pemeriksaan browser belum dijalankan.


## 2026-11-28 - Judul Dashboard mengikuti Data Saham

- Menggunakan page-heading, intro dan market-data-page bersama pada Dashboard agar ukuran judul, warna label, jarak dan posisi mengikuti Data Saham.
- Build berhasil; diff check diperiksa. Test otomatis dan pemeriksaan browser belum dijalankan.


## 2026-11-28 - Tombol navigasi Fundamental

- Mengubah tampilan Lihat Data Saham dan Buka Screener BEI menjadi tombol utama/sekunder menggunakan token tema, dengan hover dan fokus keyboard. Navigasi tetap memakai RouterLink.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan untuk perubahan tampilan kecil.


## 2026-11-28 - Warna header tabel Fundamental

- Menyamakan latar header tabel ringkasan dan riwayat metrik dengan tabel riwayat Data Saham menggunakan token app-bg, menggantikan accent-soft.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan untuk perubahan warna kecil.


## 2026-11-28 - Font tombol Fundamental

- Memperkecil font tombol Lihat Data Saham dan Buka Screener BEI menjadi text-xs.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan untuk perubahan ukuran font kecil.


## 2026-11-28 - Font aksi filter Fundamental

- Memperkecil font tombol Terapkan filter dan Reset menjadi text-xs agar sama dengan tombol navigasi Fundamental.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan untuk perubahan font kecil.


## 2026-11-28 - Field sumber laporan kosong

- Mengganti span Belum ada laporan dengan input disabled berlabel agar mengikuti ukuran dan padding kontrol global 8px/12px.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan.


## 2026-11-28 - Tampilan tombol filter Fundamental

- Memperkuat utility border/latar/warna/ukuran font dan no-underline pada button Terapkan filter dan Reset agar tidak ditimpa aturan button global tanpa layer.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan.


## 2026-11-28 - Padding Screener

- Menggunakan market-data-page pada Screener agar padding luar, lebar maksimum, jarak judul/kartu dan padding kartu mengikuti Fundamental dan Data Saham.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan untuk perubahan class layout.


## 2026-11-28 - Layout bersama seluruh menu

- Menerapkan market-data-page pada Portofolio, Risiko, Paper, Backtest, Kalender, Akun, Audit, Pengguna, Model, Sumber Data, Berita dan Analisis Pasar. Padding luar/kartu, lebar dan jarak header mengikuti Data Saham; mendukung variasi header berita/analisis.
- Build berhasil; diff check diperiksa. Test otomatis dan pemeriksaan browser/responsif/tema belum dijalankan.


## 2026-11-28 - Urutan hari kalender

- Mengubah MarketDatePicker bersama menjadi Minggu sampai Sabtu dan menyesuaikan posisi tanggal awal bulan. Berlaku pada seluruh pemakai komponen.
- Diff check diperiksa; test otomatis belum disetujui, build dan pemeriksaan visual belum dijalankan.


## 2026-11-28 - Hasil awal Screener

- Sebelumnya halaman berada dalam idle sampai tombol dijalankan. Sekarang setelah tanggal tersedia, halaman otomatis meminta hasil tanpa batas filter pada tanggal terbaru. Tidak meminta hasil jika tanggal kosong atau gagal dimuat.
- Build berhasil; diff check diperiksa. Test otomatis, respons API terautentikasi dan pemeriksaan browser belum dijalankan; ketersediaan baris backend belum diverifikasi.


## 2026-11-28 - Keterangan tanggal hasil Screener

- Merapikan keterangan menjadi Tanggal perdagangan dengan format tanggal Indonesia, pemisah titik tengah dan font text-xs.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan.


## 2026-11-28 - Perapian kontrol Screener

- Menata filter dalam grid responsif 1/2/4 kolom, menyamakan minimum tinggi field tanggal/input/tombol dan typography. Checkbox dipisahkan dalam area opsi dengan label di samping serta ukuran konsisten. Tombol aksi memakai tampilan utama tanpa underline; padding kontrol mengikuti aturan global.
- Build berhasil; diff check diperiksa. Test otomatis dan pemeriksaan browser/responsif/tema belum dijalankan.


## 2026-11-28 - Posisi tombol Screener

- Memindahkan tombol Jalankan Screener sebaris dengan opsi checkbox di sisi kanan, menggunakan flex wrap untuk layar sempit.
- Diff check diperiksa; build sebelumnya berhasil sebelum perubahan posisi ini. Test dan pemeriksaan visual belum dijalankan.


## 2026-11-28 - Catatan Screener lebih sederhana

- Menyederhanakan catatan periode, kebutuhan histori 20 sesi, data kosong dan penyesuaian aksi korporasi.
- Diff check diperiksa; test/build dan pemeriksaan visual tidak dijalankan untuk perubahan teks.


## 2026-11-28 - Ukuran catatan Screener

- Memperkecil catatan hasil Screener menjadi text-xs, mengikuti keterangan tanggal.
- Diff check diperiksa; test/build dan pemeriksaan visual tidak dijalankan untuk perubahan font kecil.


## 2026-11-28 - Tabel hasil Screener

- Menyamakan font 0.8rem, padding sel 10/12px dan latar header dengan tabel riwayat Data Saham; meratakan kolom angka ke kanan, menonjolkan simbol dan memberi hover berbasis token. Scroll horizontal tetap di tabel, region dapat difokuskan lewat keyboard.
- Build berhasil; diff check diperiksa. Test otomatis dan pemeriksaan browser/responsif/tema belum dijalankan.


## 2026-11-28 - Pagination hasil Screener

- Membatasi tampilan 10 baris per halaman dengan helper chunkPage/chunkPageNumbers yang juga dipakai Data Saham. Tetap mengambil 50 baris per chunk sesuai kontrak backend; navigasi lokal dalam chunk, mengambil chunk lain saat diperlukan, filter tetap dipertahankan. Pagination bernomor, status halaman aktif serta tombol sebelumnya/berikutnya mengikuti Data Saham. Retry mengingat offset permintaan yang gagal.
- Build berhasil; diff check diperiksa. Test otomatis dan pemeriksaan browser/API terautentikasi belum dijalankan.


## 2026-11-28 - Border kolom Screener

- Menambahkan garis vertikal antar kolom header dan isi tabel Screener menggunakan token line; border luar tetap dipakai.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan untuk perubahan border kecil.


## 2026-11-28 - Kartu pembungkus tabel Screener

- Mengoreksi interpretasi border: menghapus garis vertikal antar kolom dan menambahkan kartu luar tabel dengan border token line, padding 14px dan radius 8px. Isi tabel dipertahankan.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan.


## 2026-11-28 - Satu kartu hasil Screener

- Menghapus kartu tambahan di dalam panel hasil; judul, tabel dan pagination kembali berada dalam satu kartu seperti Data Saham.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan.


## 2026-11-28 - Border tabel dan card Screener

- Menetapkan border eksplisit scoped pada pembungkus tabel hasil dan card luarnya. Tabel memakai radius 9px serta scroll horizontal seperti Data Saham; tidak menambah card bersarang atau garis antar kolom.
- Build berhasil; diff check diperiksa. Test dan pemeriksaan visual browser belum dijalankan.


## 2026-11-28 - Border input Screener

- Menetapkan border scoped pada input filter dan card pembungkus, menggunakan token tema serta fokus keyboard. Padding tetap mengikuti aturan kontrol global.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan untuk perubahan border kecil.


## 2026-11-28 - Border solid filter Screener

- Mengganti border scoped card, field dan pembungkus tabel dengan deklarasi eksplisit 1px solid token line agar seluruh sisi memiliki style garis yang pasti.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan.


## 2026-11-28 - Border area field Screener

- Menetapkan border kotak solid pada fieldset filter dengan radius dan padding 14px, serta memperkuat border semua sisi input agar tidak tertimpa utility lain.
- Build berhasil; diff check diperiksa. Test otomatis dan pemeriksaan visual belum dijalankan.


## 2026-11-28 - Padding baris Data Saham

- Mengubah padding sel header/isi tabel Data Saham menjadi 8px vertikal dan 12px horizontal; selector khusus mengatasi aturan tabel global.
- Diff check diperiksa; test/build dan pemeriksaan visual tidak dijalankan untuk perubahan padding kecil.


## 2026-11-28 - Padding tabel Data Saham 6px

- Mengubah padding vertikal header/isi tabel Data Saham dari 8px menjadi 6px; horizontal tetap 12px.
- Diff check diperiksa; test/build dan pemeriksaan visual tidak dijalankan untuk perubahan padding kecil.


## 2026-11-28 - Padding seluruh tabel

- Memusatkan padding th/td seluruh tabel menjadi 6px vertikal dan 12px horizontal pada stylesheet global dengan prioritas di atas aturan lokal, termasuk tabel dalam dialog.
- Build berhasil; diff check diperiksa. Test otomatis dan pemeriksaan browser belum dijalankan.


## 2026-11-28 - Koreksi padding hasil Screener

- Menghapus utility padding important lokal 10px pada header/sel hasil Screener yang mengalahkan aturan global akibat urutan cascade layer important. Tabel kini mengikuti padding global 6px/12px.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan.


## 2026-11-28 - Tinggi teks tabel Screener

- Menetapkan line-height normal pada tabel hasil Screener agar tidak mewarisi tinggi baris Tailwind yang berbeda dari tabel Data Saham. Padding tetap 6px/12px.
- Diff check diperiksa; test/build dan pemeriksaan browser belum dijalankan.


## 2026-11-28 - Perapian card dan tabel Portofolio

- Menyamakan card Portofolio dan rincian komponennya dengan pola Data Saham/Screener: border luar, padding 14px, radius 8px; tabel memakai pembungkus berborder tersendiri, header app-bg, font 0.8rem/line-height normal, hover tema dan padding sel global 6px/12px.
- Form ditata grid responsif 1/2/3 kolom dengan border area filter, field berborder dan tombol ringkas tanpa underline. Warna aksi pembatalan dipertahankan. Tidak mengubah API atau alur pencatatan.
- Build berhasil sebelum pengecualian selector warna reverse-btn terakhir; diff check diperiksa. Test otomatis dan pemeriksaan browser/responsif/tema belum dijalankan.


## 2026-11-28 - Field Portofolio full width

- Menjadikan form Portofolio satu kolom di semua ukuran layar dan label/field memenuhi lebar card.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan.


## 2026-11-28 - Koreksi interpretasi field Portofolio

- Mengembalikan grid form responsif setelah klarifikasi bahwa permintaan menyangkut pemilihan saham, tanggal, lot dan biaya, bukan field satu kolom. Kontrak transaksi saat ini belum menyimpan tanggal perdagangan atau rincian biaya; keputusan perilaku diperlukan sebelum perubahan kontrak.
- Test/build belum dijalankan.


## 2026-11-28 - Transaksi Portofolio dengan rentang BEI

- Menambahkan PortfolioTradeForm dan useTradeMarket: memilih tanggal BEI tersimpan, mencari/memilih kode saham dari data tanggal itu, menampilkan low/high dan penutupan serta sumber. Harga transaksi diisi pengguna dalam rentang harian; tidak otomatis memakai penutupan. Loading, empty, error/retry dan permission denied tersedia; respons lama diabaikan dan cache dibatasi empat tanggal.
- Memasukkan jumlah lot utuh (100 saham/lot), nominal total biaya aplikasi/broker dan preview nilai transaksi/biaya/total kas menggunakan BigInt dua desimal. Validasi form mencakup rentang, kas, posisi jual dan fee; payload uang tetap string. Konfirmasi dan idempotency transaksi dipertahankan; form direset setelah berhasil. Pengguna tanpa market.view tetap memiliki form manual lama.
- Tanggal pilihan hanya acuan harga di UI, tidak disimpan sebagai tanggal transaksi; kontrak backend tidak diubah. Validasi range UI bukan kontrol backend; validasi saldo/posisi dan authorization backend tetap berlaku. Tarif biaya, tick-size, corporate action dan transaksi historis backend belum ditambahkan. FRONTEND_ARCHITECTURE.md diperbarui.
- Build akhir berhasil (1839 modul); node --check pada modul baru dan diff check berhasil. Test otomatis tidak dijalankan karena belum disetujui; browser/responsif/dark-light dan integrasi penyimpanan terautentikasi belum diperiksa.


## 2026-11-28 - Form saham saat membuat Portofolio

- Mengoreksi penempatan sesuai klarifikasi: form pilihan tanggal/saham, rentang harga, harga beli, lot dan biaya kini muncul langsung pada Buat portofolio. Kode saham menjadi nama portofolio; modal awal sebesar pembelian ditambah biaya, lalu pembelian awal dicatat. Form transaksi untuk akun yang dibuka tetap tersedia.
- Menggunakan dua endpoint yang sudah ada tanpa mengubah kontrak: create lalu trade. Jika trade gagal, akun yang berhasil dibuat dan request_id dipertahankan di memori halaman untuk tombol Lanjutkan pembelian awal; tidak menghapus akun atau menciptakan ulang saat retry. Bukan transaksi backend atomik; pending tidak bertahan setelah navigasi/reload. Tanggal tetap acuan harga, bukan tanggal transaksi tersimpan.
- Build akhir berhasil (1839 modul), diff check berhasil. Test otomatis belum disetujui; pemeriksaan browser, responsif/tema serta alur create/trade terautentikasi belum dilakukan. FRONTEND_ARCHITECTURE.md diperbarui.


## 2026-11-28 - Fee Stockbit otomatis

- Mengikuti tarif yang diberikan pengguna: beli 0,15% dan jual 0,25% termasuk PPh final 0,1%. Fee form Portofolio berbasis BEI dihitung otomatis dari nilai transaksi, read-only, tanpa menambahkan PPh lagi. Preview dan payload memakai fee yang sama; total modal/potongan kas ikut diperbarui.
- Perhitungan BigInt dengan pembulatan half-up dua desimal. Tidak mengubah transaksi lama, kontrak API atau form manual fallback tanpa akses pasar. Tarif berasal dari instruksi pengguna, tidak diverifikasi ke broker.
- Build berhasil; node --check dan diff check diperiksa. Test otomatis dan pemeriksaan browser/penyimpanan belum dijalankan.


## 2026-11-28 - Label Fee

- Mengganti label Fee Stockbit menjadi Fee tanpa mengubah tarif atau perhitungan.
- Diff check diperiksa; test/build tidak dijalankan untuk perubahan teks.


## 2026-11-28 - Placeholder form Portofolio

- Memperjelas pencarian/pilihan saham dan jumlah lot; contoh harga mengikuti harga terendah saham pada tanggal pilihan.
- Diff check diperiksa; test/build dan pemeriksaan visual tidak dijalankan untuk perubahan placeholder.


## 2026-11-28 - Enam field Buat Portofolio

- Menyusun enam field form Buat Portofolio dalam satu baris pada layar lebar (xl); breakpoint kecil tetap satu/dua kolom.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan.


## 2026-11-28 - Satu field saham Portofolio

- Menghapus input pencarian terpisah; pemilihan kode memakai satu field Saham dari daftar BEI tanggal pilihan. Form pembuatan menjadi lima kolom di layar lebar.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan.


## 2026-11-28 - Pencarian seluruh select

- Menambahkan filter pencarian label/nilai pada BaseSelect bersama dengan fokus input saat buka, hasil kosong, navigasi keyboard dan scroll opsi aktif. Pilihan tersimpan tidak berubah karena pencarian; opsi disabled tidak bisa dipilih.
- Mengganti dua select native tersisa di Paper dan PositionTrailing dengan BaseSelect; tidak ada select native tersisa pada file Vue. Kontrak service dan alur bisnis tidak berubah. FRONTEND_ARCHITECTURE.md diperbarui.
- Build berhasil (1839 modul) dan diff check diperiksa. Test otomatis belum disetujui; interaksi keyboard/screen reader, browser, responsif dan tema belum diuji langsung.


## 2026-11-28 - Field tetap sejajar setelah memilih saham

- Memindahkan blok informasi rentang harga setelah seluruh field transaksi. Blok col-span-full tidak lagi memutus baris tanggal/saham/harga/lot/fee ketika saham dipilih.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan untuk pemindahan markup.


## 2026-11-28 - Konsistensi tampilan saat refresh

- Menemukan wrapper menu-card di AppLayout membuat selector app-content > market-data-page tidak cocok lagi. Mengubah aturan layout bersama agar tetap menjangkau halaman di dalam wrapper.
- Menghapus override AppLayout yang meratakan panel menjadi border-top saja dan menghapus border kiri/kanan, padding serta latar card. Card kini mengikuti gaya halaman yang sudah disepakati, tanpa bergantung pada urutan stylesheet lazy halaman.
- Memindahkan status loading/error saham setelah semua field Portofolio agar tidak memutus baris field saat refresh/pemuatan tanggal. Penerapan tema tersimpan dipindahkan sebelum mount aplikasi.
- Build berhasil sebelum perubahan urutan applyTheme terakhir; node --check main.js dan diff check berhasil. Test otomatis belum disetujui; gejala refresh belum direproduksi/diukur di browser, dan pemeriksaan visual/responsif/tema masih tertunda.


## 2026-11-28 - Screener menunggu aksi pengguna

- Menghapus pemuatan hasil otomatis saat halaman dibuka/refresh. Hanya tanggal yang dimuat saat mount; hasil tetap idle hingga Jalankan Screener diklik.
- Diff check diperiksa; test/build dan pemeriksaan browser belum dijalankan untuk perubahan lifecycle kecil.


## 2026-11-28 - Font petunjuk Screener

- Memperkecil petunjuk Pilih filter, lalu jalankan screener menjadi text-xs mengikuti catatan lainnya.
- Diff check diperiksa; test/build tidak dijalankan untuk perubahan font kecil.


## 2026-11-28 - Font keterangan Fundamental

- Memperkecil tiga keterangan ketersediaan laporan, waktu acuan WIB dan pencarian setelah impor menjadi text-xs.
- Diff check diperiksa; test/build tidak dijalankan untuk perubahan font kecil.


## 2026-11-28 - Font pengantar filter riwayat

- Memperkecil keterangan Pilih saham dan rentang tanggal. Sumber: BEI EOD. menjadi text-xs.
- Diff check diperiksa; test/build tidak dijalankan untuk perubahan font kecil.


## 2026-11-28 - Hierarki judul seluruh menu

- Menyamakan label eyebrow seperti GRAFIK HARGA dengan MARKET DATA: ukuran 0.65rem, bobot 800, line-height 1.3 dan warna teal. Judul h1/h2/h3 memakai bold. Pengantar halaman dan subjudul/keterangan panel menjadi text-xs lewat aturan bersama dalam app-content.
- Build berhasil; diff check diperiksa. Test otomatis dan pemeriksaan browser/responsif/tema belum dijalankan.


## 2026-11-28 - Label field dan kolom global

- Menambahkan aturan global label/legend/header tabel serta label tanggal stock-filter-field menjadi text-xs dan bold, termasuk Kode saham. Berlaku dalam app-content seluruh menu.
- Diff check diperiksa; test/build dan pemeriksaan visual tidak dijalankan untuk perubahan typography kecil.


## 2026-11-28 - Satu card input Screener

- Menghapus border dan padding fieldset bagian dalam filter Screener; card luar dan border masing-masing input tetap tersedia.
- Diff check diperiksa; test/build dan pemeriksaan visual tidak dijalankan untuk perubahan style kecil.


## 2026-11-28 - Label Data Saham

- Menghapus label FILTER DATA dan GRAFIK HARGA pada tab Riwayat dan Analisis sesuai permintaan.
- Diff check diperiksa; test/build tidak dijalankan untuk penghapusan teks.


## 2026-11-28 - Loading bar global

- Menambahkan GlobalLoading dan shared/loading: indikator progress di tengah viewport mengikuti counter request fetch API satu origin serta perpindahan route. Counter dibersihkan pada respons/error/navigasi pengganti agar redirect tidak menyisakan loading. Pelacakan fetch selesai saat header diterima, tidak menunggu parsing body.
- Memasang tracker sebelum mount; indikator ditunda 150ms agar request cepat tidak berkedip, memakai token tema, status aksesibel dan prefers-reduced-motion. Tidak menghalangi klik atau mengganti loading/error lokal. FRONTEND_ARCHITECTURE.md diperbarui.
- Build akhir berhasil (1842 modul); node --check modul loading/router dan diff check diperiksa. Test otomatis belum disetujui; browser, navigasi/redirect terautentikasi dan tampilan responsif/tema belum diperiksa langsung.


## 2026-11-28 - Spinner global mengikuti FDS

- Membaca referensi D:/Office/FDS/fds-jateng/fds-fe-new/src/components/ui/GlobalLoadingBar.vue. Mengganti progress bar/kartu menjadi spinner berputar 22px dan Memuat data di tengah layar, overlay tipis blur 1px, fade 0,18 detik dan rotasi 0,7 detik. Warna memakai token aplikasi; reduced-motion dipertahankan. Overlay mengikuti referensi dan menahan klik saat tampil.
- Build berhasil; diff check diperiksa. Test otomatis serta pemeriksaan browser/tema belum dijalankan.


## 2026-11-28 - Tampilkan halaman sekaligus setelah loading awal

- Memisahkan render dan visibilitas: route/layout tetap mounted untuk menjalankan request awal, tetapi tidak terlihat sampai request selesai dan idle 150ms, nextTick serta font siap. Spinner berada di luar konten yang disembunyikan. Perubahan route mengulang fase ini; request lanjutan tidak menyembunyikan halaman yang sudah tampil.
- Pelacakan loading mencakup pembacaan body respons API (json/text/blob/arrayBuffer/formData), bukan hanya header; finally membersihkan counter jika parsing gagal. Clone/stream tidak dilacak. Dokumentasi arsitektur diperbarui.
- Build akhir berhasil (1842 modul), node --check loading.js dan diff check diperiksa. Test otomatis belum disetujui; sinkronisasi tampilan/refresh dan navigasi langsung belum diverifikasi di browser.


## 2026-11-28 - Skeleton loading awal

- Menambahkan AppLoadingSkeleton untuk placeholder sidebar/header, judul, card field dan tabel saat menunggu halaman awal siap. Menyesuaikan layar kecil, sidebar collapsed, token dark/light dan reduced-motion. Halaman asli tetap mounted di balik skeleton dan ditampilkan setelah siap.
- Spinner global disembunyikan selama skeleton awal; aktivitas API setelah halaman terbuka tetap memakai spinner. Skeleton bersifat bersama/generik, belum spesifik untuk tiap halaman.
- Build berhasil (1844 modul); diff check diperiksa. Test otomatis belum disetujui; pemeriksaan browser, responsif dan dark/light belum dijalankan.


## 2026-11-28 - Jarak skeleton lebih longgar

- Memperbesar padding konten/card skeleton, jarak antarfield/card serta padding baris tabel placeholder.
- Diff check diperiksa; test/build dan pemeriksaan visual tidak dijalankan untuk perubahan spacing kecil.


## 2026-11-28 - Dropdown menutup setelah memilih

- Mencegah default activation label dan bubbling klik pada opsi BaseSelect. Opsi berupa div di dalam label sebelumnya dapat meneruskan aktivasi ke trigger sehingga dropdown terbuka kembali setelah choose menutupnya. Perbaikan berlaku global.
- Build berhasil; diff check diperiksa. Test otomatis dan reproduksi klik di browser belum dijalankan.


## 2026-11-28 - Batas panjang input harga Portofolio

- Mengubah field harga menjadi text/inputmode decimal dengan maxlength 5 agar batas karakter berlaku pada ketik/paste; format angka dan validasi rentang low/high tetap digunakan. Menambahkan validasi panjang di form sebagai pemeriksaan tambahan.
- Diff check diperiksa; test/build dan pemeriksaan browser belum dijalankan untuk perubahan atribut input.


## 2026-11-28 - Contoh jumlah lot

- Mengganti placeholder jumlah lot menjadi Contoh: 1 lot.
- Diff check diperiksa; test/build tidak dijalankan untuk perubahan teks.


## 2026-11-28 - Ringkasan perhitungan transaksi

- Merapikan jumlah saham, nilai transaksi, biaya dan total menjadi empat kotak responsif dengan angka tabular, pemisah ribuan Indonesia dan satuan saham. Total diberi penekanan menggunakan token accent/blue; angka panjang dapat membungkus tanpa overflow.
- Build berhasil; diff check diperiksa. Test otomatis dan pemeriksaan browser/responsif/tema belum dijalankan.


## 2026-11-28 - Warna ringkasan transaksi seragam

- Menghapus penekanan biru khusus total potongan kas agar seluruh kotak ringkasan memakai warna yang sama.
- Diff check diperiksa; test/build tidak dijalankan untuk perubahan warna kecil.


## 2026-11-28 - Panel informasi harga pilihan

- Merapikan kode saham/tanggal dalam header panel; rentang harga, penutupan dan sumber disusun sebagai tiga kolom responsif. Tanggal memakai format Indonesia dan source bei.public.eod ditampilkan sebagai BEI EOD. Typography text-xs dan token tema konsisten.
- Build berhasil; diff check diperiksa. Test otomatis dan pemeriksaan browser/responsif/tema belum dijalankan.


## 2026-11-28 - Posisi tanggal saham pilihan

- Mendekatkan tanggal ke kode saham pada header panel harga dengan menghapus justify-between.
- Diff check diperiksa; test/build tidak dijalankan untuk perubahan jarak kecil.


## 2026-11-28 - Rincian modal konfirmasi Portofolio

- Merapikan konfirmasi pembuatan menjadi rincian per baris: jumlah lot/saham, harga per saham, nilai pembelian, fee dan total modal awal. Angka memakai pemisah ribuan Indonesia dan format rupiah melalui helper presisi yang sama.
- Mendukung newline pesan modal dengan whitespace-pre-line. Seluruh tombol modal termasuk Ya, buat dan Batal diberi no-underline important agar aturan button global tidak memberi garis bawah.
- Build berhasil sebelum penambahan no-underline terakhir; diff check diperiksa. Test otomatis dan pemeriksaan browser belum dijalankan.


## 2026-11-28 - Ukuran tombol modal konsisten

- Menyamakan semua tombol aksi SweetAlert (konfirmasi/batal/deny) dengan ukuran tombol menu: padding 8px/12px, tinggi otomatis dengan minimum berbasis line-height/ikon, radius 8px, font text-xs dan tanpa underline. Aturan di stylesheet modal karena elemen modal dirender di luar wrapper App.
- Diff check diperiksa; test/build dan pemeriksaan visual tidak dijalankan untuk perubahan ukuran tombol kecil.


## 2026-11-28 - Portofolio saya sebagai tabel langsung

- Menghapus card pembungkus daftar Portofolio saya dan mempertahankan tabel berborder langsung dengan nama, modal awal, kas tersedia dan aksi Buka. Nominal memakai format rupiah, header tetap tampil ketika kosong, serta pagination dan scroll horizontal dipertahankan.
- Build berhasil; diff check diperiksa. Test otomatis serta pemeriksaan browser/responsif belum dijalankan.


## 2026-11-28 - Dua card Portofolio

- Mengembalikan card luar Portofolio saya, sehingga form Buat portofolio dan tabel daftar tampil sebagai dua card terpisah.
- Diff check diperiksa; test/build tidak dijalankan untuk perubahan class. Permintaan Edit/Hapus masih menunggu klarifikasi cakupan edit dan penanganan riwayat; endpoint terkait belum tersedia.


## 2026-11-28 - Hapus Portofolio dari tabel

- Menambahkan tombol Hapus dengan izin portfolio.manage dan DELETE endpoint terautorisasi, origin check serta ownership scope. Penghapusan berupa penanda archive_portfolio pada audit yang sudah ada, bukan penghapusan ledger/schema. Row lock menyerialisasi archive dan mutasi; retry idempotent. Daftar mengecualikan arsip sebelum pagination; guard owned menolak akses/mutasi baru pada arsip termasuk trailing.
- Membersihkan rincian terpilih setelah hapus dan memperbaiki halaman terakhir yang kosong. Konfirmasi dibuat ringkas tanpa ikon besar; pesan berhasil berupa teks status sederhana. Helper confirmAction mendukung opsi compact secara kompatibel. Dokumentasi arsitektur diperbarui.
- Memperluas test_portfolio untuk origin/ownership, penghapusan berulang, blok mutasi setelah arsip dan retensi saldo/ledger; test belum dijalankan karena izin pengujian belum diberikan. Build frontend berhasil sebelum koreksi specificity ukuran modal compact terakhir; syntax Python via ast.parse dan diff check berhasil. Tidak menjalankan migrasi atau mengubah data aktif. Browser/API terautentikasi belum diverifikasi. Permintaan Edit masih menunggu cakupan.


## 2026-11-28 - Portofolio terpadu, modal dan riwayat

- Menyatukan daftar/form/rincian di card Portofolio saya. Tambah saham membuka form pembelian awal; aksi per akun membuka beli tambahan atau jual. Klik baris membuka rincian/riwayat tanpa tombol Riwayat; action buttons tidak memicu toggle baris. Tool kas/posisi/analisis lama tetap tersedia sebagai detail lipat.
- Menambahkan opt-in with_market pada API daftar dengan otorisasi market.view tambahan: modal posisi, nilai saham, untung/rugi belum terealisasi dan total nilai termasuk kas, memakai satu tanggal BEI terbaru. Perhitungan Decimal dan provenance dipertahankan; harga hilang tidak dianggap nol. Tampilan membedakan modal awal dengan biaya posisi, dan menjelaskan P/L belum dikurangi fee jual.
- Memisahkan riwayat beli/jual ke PortfolioTransactions, masing-masing pagination 10 baris dan filter side backend sebelum pagination. Entri pembatalan tetap diberi status; aksi pembatalan memakai alur audit lama.
- Menambahkan dropdown Ubah nama saja dan PATCH terotorisasi/ownership/row lock dengan audit rename. Ukuran tombol mengikuti aturan global, warna edit/delete dibedakan dengan token; hapus memiliki konfirmasi danger dan modal hasil sukses/gagal global yang ringkas.
- Mengisolasi grid field transaksi agar kolom tidak bergeser oleh status/ringkasan, menyamakan font/line-height kontrol, mempertahankan konten saat refresh daftar, dan meratakan judul serta seluruh header/isi tabel Portofolio ke kiri sesuai koreksi pengguna.
- Build frontend berhasil (1846 modul) sebelum perubahan text-right menjadi text-left terakhir; syntax Python via ast.parse, node --check modul service/alert dan diff check diperiksa. Test integrasi diperluas untuk rename/isolation dan filter riwayat tetapi belum dijalankan karena belum disetujui. Valuasi BEI baru, backend API dan interaksi browser/responsif/tema belum diuji langsung. Tidak menjalankan migrasi/perubahan data aktif.


## 2026-11-28 - Stabilitas rincian posisi/kas/analisis

- Menambahkan scrollbar-gutter stable pada area scroll layout agar lebar halaman tidak berubah ketika rincian panjang dibuka. Menonaktifkan scroll anchoring pada rincian Portofolio dan membatasi lebar wrapper/card/tabel di bagian analisis; form rincian memakai grid responsif dengan minimum lebar kolom nol.
- Build berhasil (1846 modul); diff check diperiksa. Test otomatis belum disetujui dan pergeseran visual belum direproduksi/diukur langsung di browser.


## 2026-11-28 - Loading lokal klik portofolio dan label Tambah Lot

- Mengganti rangkaian spinner global saat klik baris dengan loading lokal untuk details, transactions, cash history dan audit. Tracker fetch mendukung globalLoading false yang tidak dikirim ke server. Rincian lama tetap mounted dan tertutup skeleton inert ketika memuat; pemuatan pertama menyediakan area placeholder. Sequence guard mengabaikan respons detail lama.
- Mengganti label aksi Tambah saham/lot dan judul formnya menjadi Tambah Lot.
- Build frontend diperiksa; node --check loading/service dan diff check berhasil. Test otomatis belum disetujui; glitch klik belum direproduksi/diukur langsung di browser. Dokumentasi arsitektur diperbarui.


## 2026-11-28 - Tombol tabel lebih kecil

- Mengecualikan tombol di dalam tabel dari sizing kontrol global App. Menambahkan sizing aksi tabel bersama: padding 4px/8px, font 0.7rem, line-height 1.25, minimum tinggi 26px dan radius 6px. Tombol favorit ikon dan pemicu detail simbol mempertahankan ukuran khususnya. Warna aksi tidak berubah.
- Build berhasil; diff check diperiksa. Test otomatis dan pemeriksaan visual browser belum dijalankan.


## 2026-11-28 - Hover data dan tombol

- Menambahkan hover/focus-within baris tabel berbasis accent-soft. Tombol shell aplikasi, tombol modal dan tautan bertampilan tombol mendapat sorotan ringan brightness/ring tanpa perubahan posisi. Tombol disabled dan sidebar overlay dikecualikan; opsi dropdown tetap memakai hover komponen bersama. Transisi mengikuti prefers-reduced-motion.
- Build berhasil sebelum perluasan selector tombol ke shell terakhir; diff check diperiksa. Test otomatis dan pemeriksaan browser/tema belum dijalankan.


## 2026-11-28 - Hover tombol lebih ringan

- Menghapus ring box-shadow hover tombol dan melembutkan brightness menjadi 0.96; hover tidak lagi menambah garis tebal di luar tombol.
- Diff check diperiksa; test/build tidak dijalankan untuk perubahan hover kecil.


## 2026-11-28 - Ukuran editor nama Portofolio

- Memberi tombol Simpan perubahan/Batal class ui-button-compact yang mengikuti ukuran aksi tabel 4px/8px, font 0.7rem dan minimum tinggi 26px; mengecualikannya dari sizing tombol besar App. Field nama memakai line-height lebih lega sehingga minimum tinggi global mengikuti sekitar 39px tanpa mengubah padding 8px/12px.
- Build berhasil; diff check diperiksa. Test otomatis dan pemeriksaan browser belum dijalankan.


## 2026-11-28 - Ukuran aksi Ubah dan Hapus

- Menetapkan ui-button-compact secara eksplisit pada tombol Ubah dan Hapus di tabel Portofolio, sama seperti aksi editor nama.
- Diff check diperiksa; test/build tidak dijalankan untuk perubahan class kecil.


## 2026-11-28 - Warna Tambah Lot dan Jual

- Menambahkan varian tombol buy hijau/teal dan sell biru menggunakan token tema serta latar tipis seperti Ubah/Hapus. Tombol Tambah Lot dan Jual memakai class compact secara eksplisit.
- Diff check diperiksa; test/build dan pemeriksaan visual belum dijalankan untuk perubahan warna kecil.


## 2026-11-28 - Menghapus edit nama Portofolio

- Mengoreksi interpretasi Ubah: menghapus tombol/form edit nama, service rename dan endpoint PATCH beserta schema/repository terkait. Nama pembuatan baru tetap mengikuti kode saham. Tidak mengubah nama/data lama atau menghapus audit historis.
- Build berhasil; syntax Python via ast.parse dan diff check berhasil. Test otomatis dan pemeriksaan browser belum dijalankan. Dokumentasi arsitektur diperbarui untuk menandai implementasi rename sebelumnya tidak berlaku lagi.


## 2026-11-28 - Typography analisis dan form trailing

- Menyamakan typography rincian Posisi, kas, dan analisis: judul bagian 0.98rem bold, subjudul text-sm bold, keterangan/label/input/tombol text-xs; tabel tetap 0.8rem dengan padding global.
- Form Trailing stop posisi memakai tiga field dan satu tombol dalam satu baris pada xl; breakpoint kecil satu/dua kolom. Typography/line-height kontrol disamakan agar tingginya sejajar. Aturan grid Portofolio umum tidak lagi menimpa trailing-form.
- Build akhir berhasil (1847 modul); diff check diperiksa. Test otomatis dan pemeriksaan browser/responsif/tema belum dijalankan.


## 2026-11-28 - Ukuran field Tambah saham konsisten

- Menyamakan input, trigger select dan pemilih tanggal pada form tambah/beli/jual menjadi text-xs, line-height 1.5, box-border, radius 8px dan lebar penuh kolom. Dengan padding global 8px/12px, tinggi minimum seluruh kontrol mengikuti 36px. Memperbaiki tombol submit flex agar tidak meregang selebar form. Susunan kolom dipertahankan.
- Build berhasil (1847 modul); diff check diperiksa. Test otomatis dan pemeriksaan browser belum dijalankan.


## 2026-11-28 - Tombol buat portofolio sejajar field

- Memindahkan submit ke grid field transaksi: satu baris pada desktop, susunan responsif pada layar kecil. Tombol mengikuti lebar kolom saham dan tinggi minimum 36px dengan teks satu baris.
- Test/build dan pemeriksaan visual belum dijalankan; test menunggu persetujuan pengguna. PROJECT_CONTEXT.md tidak ditemukan di lokasi acuan.


## 2026-11-28 - Tinggi input transaksi dan pencarian select

- Menetapkan min-height 38px dan padding eksplisit pada kontrol transaksi serta pencarian BaseSelect agar input harga/lot/fee dan pencarian tidak tampak kecil dibanding trigger saham.
- Diff check dijalankan. Test/build dan pemeriksaan visual belum dijalankan; test belum mendapat persetujuan.


## 2026-11-28 - Pencarian select lebih ringkas

- Mengecilkan pencarian BaseSelect menjadi tinggi minimum 32px dengan padding 6px/10px sesuai permintaan pengguna.
- Diff check dijalankan; test/build dan pemeriksaan browser belum dijalankan.


## 2026-11-28 - Saham dan jenis otomatis pada Tambah Lot/Jual

- Form transaksi posisi memakai saham portofolio (posisi pertama, atau nama kode saham saat posisi kosong); pilihan saham hanya tersedia saat membuat portofolio. Jenis otomatis dari tombol Tambah Lot/Jual.
- Saham tetap terpilih setelah ganti tanggal; jika data harga tidak tersedia submit dinonaktifkan dan pesan ditampilkan. Grid transaksi disesuaikan menjadi lima kolom.
- Diff check dijalankan; test/build dan pemeriksaan visual belum dijalankan (test belum disetujui).


## 2026-11-28 - Akses Atur kas sebelum transaksi

- Memindahkan form mutasi kas yang sudah ada ke awal detail portofolio sebelum Tambah Lot/Jual dan mengganti judul menjadi Atur kas. Pengguna dapat mencatat setoran sendiri; validasi saldo dan ledger tetap berlaku.
- Diff check diperiksa; test/build dan browser belum dijalankan.


## 2026-11-28 - Toggle Atur kas

- Tombol Atur kas di kiri Tambah saham membuka/menutup form dan riwayat kas pada detail portofolio. Saat belum memilih portofolio, tampil petunjuk memilih baris tabel.
- Diff check dijalankan; test/build dan pemeriksaan browser belum dijalankan.


## 2026-11-28 - Kas global per pengguna tanpa tabel baru

- Menambahkan GET /api/v1/portfolios/wallet dan POST /wallet/cash-entries dengan autentikasi, permission serta scope pengguna. Kas global menjumlah saldo ledger portofolio milik user termasuk arsip; modal bersih dihitung dari opening cash + setoran - penarikan, tanpa dividen.
- Membeli saham memakai kas global melalui pasangan transfer ledger internal atomik bila saldo tersebar di portofolio lama. Semua penulis kas memakai advisory transaction lock per user. Transfer internal tidak dapat dibatalkan terpisah. Tidak menghapus data lama, menambah tabel/dependency, atau menjalankan migrasi.
- Saldo lama digabung secara agregat tanpa mengubah modal historis. Bila user belum punya portofolio, mutasi pertama memakai record Kas akun di tabel portfolio yang sama, ditandai audit dan disembunyikan dari daftar saham. Pembelian baru tidak lagi membuat modal otomatis.
- UI Atur kas di kiri Tambah saham: toggle panel lebar penuh dengan tinggi sesuai isi, jenis + nominal + Simpan; referensi hanya untuk dividen. Saldo kas dan total modal ditampilkan sekali per user; kolom kas/modal awal per saham dihapus.
- Build frontend berhasil (1847 modul) sebelum penyesuaian terakhir lebar responsif; syntax Python dan diff check berhasil. Test otomatis termasuk isolasi user, concurrency, idempotensi dan rekonsiliasi belum dijalankan karena belum mendapat persetujuan pengguna. Browser/tema/responsif belum diperiksa.


- Validasi akhir: build frontend setelah penyesuaian lebar penuh berhasil (1847 modul); pemeriksaan syntax Python akhir berhasil.


## 2026-11-28 - Saldo wajib sebelum tambah saham

- Mengganti istilah kas menjadi saldo pada halaman portofolio dan form transaksi. Saat saldo nol, Tambah saham membuka Atur saldo dengan jenis Tambah saldo dan petunjuk pengisian. UI tetap ringkas dan lebar penuh.
- Backend create_portfolio memeriksa saldo user di bawah lock sebelum membuat portofolio tanpa modal; transaksi beli tetap memeriksa kecukupan saldo global secara atomik. Identifier cash dan kontrak field API dipertahankan untuk kompatibilitas.
- Test otomatis dan pemeriksaan browser belum dijalankan karena pengujian belum disetujui.


## 2026-11-28 - Standar ukuran tombol aksi global

- Memusatkan token ukuran tombol aksi: min-height 26px, height auto, padding 4px/8px, font .7rem semibold, line-height 1.25, radius 6px. Diterapkan pada ui-button, action, submit dan tombol dialog. Lebar mengikuti layout/teks; kontrol select/tanggal/ikon tetap memakai ukuran komponen.
- Test otomatis dan pemeriksaan browser belum dijalankan; test belum disetujui.


## 2026-11-28 - Batalkan ukuran tombol aksi global

- Sesuai koreksi pengguna, menghapus override/token ukuran global yang baru ditambahkan dan mengembalikan ui-button ke ukuran sebelumnya. Ukuran compact 26px tetap berlaku pada aksi tabel.
- Diff check dijalankan; test/build dan pemeriksaan browser tidak diulang untuk pengembalian CSS ini.


## 2026-11-28 - Kontrol form global sinkron

- Standar global input teks/angka/tanggal/pencarian, native select, BaseSelect dan MarketDatePicker: tinggi 38px, padding 8px/10px, font .82rem, line-height 20px, radius 8px. Tombol aksi/form mengikuti tinggi minimum 38px; aksi tabel tetap 26px. Textarea memakai tinggi minimum dua baris kontrol; checkbox/radio/range/file/color tetap sesuai fungsi.
- Ukuran pencarian select kini mengikuti standar input global sesuai permintaan terbaru. Design tokens dipusatkan di main.css; warna dan lebar mengikuti komponen.
- Test otomatis dan pemeriksaan browser/responsif/tema belum dijalankan; test belum disetujui.


## 2026-11-28 - Komponen kontrol reusable dan refaktor Tailwind

- Menambah BaseInput (native input/textarea, v-model dan modifiers, event/attributes/validity/focus diteruskan) dan BaseButton (standard/compact serta default/primary/danger/buy/sell/edit). Keduanya diregistrasikan sebagai primitive aplikasi di main.js. Input form/pencarian dan tombol aksi menu dipindahkan ke komponen; kontrol checkbox/file serta tombol ikon dan navigasi khusus tetap native sesuai fungsi.
- BaseSelect menggunakan BaseInput untuk pencarian dan token tinggi yang sama pada trigger; pemeriksaan keyboard target diperbarui ke element native. MarketDatePicker memakai ukuran kontrol bersama.
- Memindahkan 232 aturan selector sederhana ke utility Tailwind dalam template di seluruh halaman/komponen. Menormalisasi 2357 arbitrary property utilities ke bentuk utility Tailwind. Menghapus override ukuran per halaman pada pemakaian BaseInput/BaseButton agar ukuran berasal dari komponen.
- main.css menjadi entry 8 baris yang mengimpor tokens/foundation/layout/dashboard/news/pages/controls. Aturan kompleks untuk tema, selector turunan, responsif, state dan animasi tetap memakai CSS berbasis Tailwind @apply. Reset native ditempatkan pada layer base agar tidak menimpa utility komponen. Tidak menambah dependency atau mengubah kontrak API.
- Build frontend berhasil (1849 modul) sebelum pembersihan terakhir utility ukuran; diff check diperiksa. Test otomatis/v-model runtime, keyboard dropdown, pemeriksaan browser, dark/light dan breakpoint belum dijalankan karena fase test belum disetujui. PROJECT_CONTEXT.md tidak tersedia pada lokasi acuan.


- Validasi akhir setelah pembersihan utility ukuran: npm run build berhasil (1849 modul) dan git diff --check pada src berhasil. Pengujian runtime/browser tetap ditunda.


## 2026-11-28 - Satu stylesheet global style.css

- Menggabungkan token, foundation, layout, dashboard, news, pages, controls, Tailwind entry dan tema alert ke src/assets/styles/style.css. main.js mengimpor satu stylesheet global. File modul CSS dan entry main.css/tailwind.css lama dihapus; referensi Tailwind pada SFC diarahkan ke style.css. Utility komponen tetap di template; aturan scoped SFC yang sudah ada tetap berada pada komponennya.
- Mengikuti koreksi pengguna: tidak memakai berkas global CSS terpisah per modul. Test otomatis dan pemeriksaan browser belum dijalankan.


- Penyelesaian konsolidasi: 24 blok style SFC juga dipindah ke style.css. Selector scoped dikompilasi dengan namespace data-v-ui yang diterapkan pada template agar aturan antar-komponen tetap terisolasi. Tidak ada lagi file CSS lain atau blok style SFC di src. Build sebelumnya berhasil; validasi akhir dijalankan setelah penyesuaian namespace.


- Validasi akhir: build berhasil (1824 modul), namespace selector sesuai template, src hanya memiliki satu file CSS, dan diff check lolos. Pengujian otomatis dan browser belum dijalankan.


## 2026-11-28 - Border pemilih tanggal

- Menetapkan border 1px solid dengan token --line secara eksplisit pada .market-date-trigger di style.css agar outline pemilih tanggal konsisten dengan kontrol form lain dan tidak bergantung pada utility border di template.
- Diff check dijalankan; test otomatis dan pemeriksaan browser belum dijalankan.


## 2026-11-28 - Tinggi kontrol global 32px

- Mengubah --control-height ke 32px dan padding vertikal ke 5px (line-height 20px + padding 10px + border 2px). BaseInput, BaseSelect, pemilih tanggal dan tombol standar mengikuti token; tombol aksi tabel tetap compact.
- Diff check dijalankan. Test/build dan browser tidak diulang untuk perubahan token ukuran ini.


## 2026-11-28 - Hapus underline pemilih tanggal

- Menonaktifkan text-decoration pada trigger dan tombol kalender melalui .market-date-picker button di style.css.
- Diff check dijalankan; test/build dan browser tidak diulang untuk perubahan dekorasi ini.


## 2026-11-28 - Rincian tabel portofolio

- Menambah kolom jumlah lot, rata-rata beli termasuk fee, harga penutupan BEI dan persentase untung/rugi berjalan; tabel menjadi 9 kolom termasuk aksi. Tetap memakai scroll internal dan ukuran tombol compact.
- API list with_market menambahkan total_quantity, position_count, average_buy_price, closing_price dan unrealized_pnl_percent secara kompatibel tanpa mengubah field lama. Semua agregasi tetap dibatasi user pemilik. Nilai uang/persentase dihitung Decimal; rata-rata/harga per saham hanya tersedia untuk satu simbol aktif agar tidak mencampur harga saham berbeda.
- Test otomatis dan pemeriksaan browser belum dijalankan karena belum ada persetujuan pengujian.


## 2026-11-28 - Kompatibilitas rincian posisi dan warna P/L

- Diagnosis read-only melalui repository terbaru: dua baris portofolio memiliki seluruh field tambahan. Respons API/proses yang digunakan browser belum dapat dikonfirmasi; port 8000 juga digunakan relay WSL dan Portainer.
- Service frontend melengkapi field baru yang belum dikirim endpoint list dari detail posisi pemilik yang sudah tersedia, dengan maksimum empat request paralel. Tidak mengganti nilai null yang sengaja dikirim backend atau mengarang harga pasar. Perhitungan rata-rata dan persentase menggunakan BigInt sen/rupiah dengan pembulatan half-up.
- Nominal dan persentase untung/rugi: positif memakai --market-up, negatif --market-down, nol netral, data kosong muted.
- Test otomatis dan pemeriksaan browser belum dijalankan; diagnosis database hanya membaca agregat tanpa mengubah data.


## 2026-11-28 - Reset saldo dan portofolio atas permintaan pengguna

- Pengguna meminta reset langsung tanpa backup. Akun target dicocokkan secara unik berdasarkan saldo/modal yang dilaporkan, dikunci per user, dan seluruh portofolio lamanya diarsipkan dengan audit reset_portfolio. Ledger historis tetap disimpan; tidak mengubah akun/user lain atau data pasar.
- Wallet summary, sumber pendanaan pembelian, dan pemeriksaan saldo sebelum pembuatan portofolio mengecualikan record reset. Setoran berikutnya memulai saldo baru melalui ledger baru, tanpa tabel/migrasi baru.
- Operasi reset selesai atomik. Verifikasi read-only: saldo 0, modal bersih 0, portofolio aktif 0. Syntax Python dan diff check dijalankan; test otomatis/browser tidak dijalankan.


## 2026-11-28 - Hapus underline kontrol interaktif global

- Menemukan reset button lama memakai text-decoration underline. Mengganti default menjadi no-underline dan menetapkan tombol, select, summary, role button/combobox/option tanpa underline di style.css.
- Diff check dijalankan; test otomatis dan pemeriksaan browser belum dijalankan.


## 2026-11-28 - Focus ring tipis dan rapat

- Focus outline kontrol global menjadi 1px dengan offset 0 dan warna tema 65%; shadow fokus bertumpuk dinonaktifkan. BaseInput/BaseButton mengikuti ukuran outline tersebut; indikator keyboard tetap terlihat.
- Diff check dijalankan; test otomatis dan pemeriksaan browser belum dijalankan.


## 2026-11-28 - Kartu ringkasan saldo dan modal

- Mengganti teks ringkasan saldo/modal menjadi dua kartu compact dengan ikon Wallet/Landmark, aksen teal/biru dari token tema, nominal tabular dan latar tipis. Grid satu kolom di mobile dan dua kolom mulai sm; nominal panjang dapat membungkus agar tidak overflow.
- Menggunakan utility Tailwind di template tanpa stylesheet atau dependency baru. Diff check dijalankan; test otomatis dan browser belum dijalankan.


## 2026-11-28 - Ringkas petunjuk tambah saham

- Menghapus paragraf saldo yang berulang dan meringkas petunjuk menjadi pemilihan tanggal/saham, harga sesuai rentang bursa, serta 1 lot = 100 saham. Petunjuk transaksi posisi menyesuaikan saham yang sudah ditetapkan.
- Diff check dijalankan; test/build dan browser tidak diulang untuk perubahan teks.


## 2026-11-28 - Dropdown tidak menggeser halaman

- Mengganti scrollIntoView pada BaseSelect dengan pengaturan scrollTop lokal menu, memperhitungkan area pencarian sticky. Membuka, memilih dan menutup dropdown menggunakan focus preventScroll agar halaman/tabel tidak ikut bergeser.
- Diff check dijalankan; test otomatis dan pemeriksaan browser belum dijalankan.


- Menambahkan scrollbar-gutter stable pada app-content dan menu BaseSelect, serta containment scroll dropdown. Berlaku lintas menu melalui style.css dan komponen bersama, sehingga muncul/hilang scrollbar tidak mengubah lebar konten.


## 2026-11-28 - Rapikan dropdown jenis saldo

- Jenis saldo menggunakan BaseSelect tanpa pencarian dan centang; opsi aktif ditandai latar token accent-soft. Menambah props searchable/showCheck (default true) agar perilaku dropdown lain tetap kompatibel.
- Diff check dijalankan; test otomatis dan browser belum dijalankan.


## 2026-11-28 - Lebar jenis saldo dan arrow dropdown

- Kolom Jenis saldo berbagi ruang penuh dengan nominal, menggantikan lebar tetap 160px. Trigger BaseSelect memakai grid minmax(0,1fr) + 6px untuk memisahkan label dan arrow; arrow menjadi 6px dengan stroke 1.5px agar lebih ringkas dan tidak terpotong.
- Diff check dijalankan; test otomatis dan browser belum dijalankan.


## 2026-11-28 - Kembalikan lebar form, rapikan isi dropdown

- Mengembalikan lebar Jenis saldo ke 160px pada sm sesuai preferensi pengguna. Menghapus reserved scrollbar gutter dari menu BaseSelect agar opsi memakai lebar menu; scrollbar-gutter halaman tetap stable. Menu menahan overflow horizontal dan scroll tetap lokal. Arrow 6px dipertahankan.
- Diff check dijalankan; test/build dan browser tidak diulang untuk penyesuaian CSS ini.


## 2026-11-28 - Hilangkan double scrollbar saat dropdown terbuka

- Memindahkan menu BaseSelect melalui Teleport ke body dengan posisi fixed mengikuti field. Menu dibatasi viewport, dapat membuka ke atas bila ruang bawah tidak cukup, dan mengikuti resize/scroll/visual viewport. Keyboard, pencarian, klik luar dan scroll lokal disesuaikan untuk menu yang dipindah.
- Shell aplikasi menahan scroll body dan memakai app-content sebagai scroll utama (min-height 0); login tetap dapat scroll normal. Dengan posisi fixed dropdown tidak memperluas scroll area halaman. Semua aturan global tetap di style.css.
- Diff check dijalankan; test otomatis, pemeriksaan browser/keyboard dan mobile viewport belum dijalankan karena test belum disetujui.


## 2026-11-28 - Skeleton, sidebar dan typography tab riwayat

- Mendesain ulang AppLoadingSkeleton dengan geometri shell asli (topbar, sidebar expanded/collapsed), field 32px, baris menu 36px, tabel lebih compact, serta susunan dashboard/login yang sesuai konteks. Menggunakan utility Tailwind dan pulse yang menghormati reduced motion.
- Menyamakan navigasi sidebar pada token baris 36px/ikon 18px, padding/label rapi dan mode collapsed berpusat. Tombol ikon header/menu mengikuti kontrol global 32px.
- Menghapus controlSizing lama di App.vue yang menimpa ukuran primitive. Ukuran kini berasal dari komponen dan token global.
- Tab Riwayat pembelian/penjualan ditegaskan text-xs dengan tinggi kontrol global dan padding yang sesuai.
- Diff check dijalankan; test otomatis dan pemeriksaan browser/responsif/dark-light belum dijalankan karena belum ada persetujuan fase test.


## 2026-11-28 - Koreksi sidebar: skeleton mengikuti layout asli

- Menghapus override sidebar/header yang ditambahkan pada perubahan skeleton: baris menu, ikon, padding dan tombol asli kembali memakai CSS sebelumnya. Skeleton menggunakan struktur sidebar-brand/sidebar/nav yang sama sehingga mengikuti ukuran sidebar sebenarnya, termasuk mode collapsed; perubahan hanya pada placeholder.
- Penghapusan override controlSizing lama tetap berlaku untuk primitive form global. Test otomatis/browser belum dijalankan.


## 2026-11-28 - Hapus permanen transaksi salah input atas permintaan pengguna

- Menambah DELETE /api/v1/portfolios/{portfolio_id}/transactions/{transaction_id} dengan ReversalInput, autentikasi/permission/CSRF dan scope pemilik. Endpoint reversal lama tetap kompatibel.
- Penghapusan transaksi aktif memakai koreksi saldo/posisi yang sama dengan reversal dalam satu transaksi database dan lock pengguna/portofolio. Transaksi lanjutan per simbol dan kecukupan saldo tetap diperiksa. Baris pembalik dihapus terlebih dahulu lalu transaksi asal agar self-FK RESTRICT tetap valid. Transaksi yang sudah dibatalkan dapat dihapus bersama pasangan pembalik tanpa koreksi saldo dua kali.
- Request idempotent dicatat pada audit delete_transaction; snapshot koreksi dan alasan tetap tersimpan untuk audit. Permintaan pengguna mengizinkan penghapusan baris transaksi untuk salah input; tidak melakukan penghapusan massal atau menghapus data langsung tanpa memilih transaksi.
- UI menggunakan tombol Hapus dan dialog alasan yang menjelaskan penghapusan permanen serta koreksi saldo/posisi. Mutasi saldo tetap menggunakan pembatalan ledger lama.
- Build frontend, syntax Python dan diff check berhasil. Test transaksi/database, user isolation, retry dan rollback belum dijalankan karena fase pengujian belum disetujui; pemeriksaan browser juga belum dijalankan.


## 2026-11-28 - Skeleton mengikuti susunan konten

- Mengoreksi skeleton konten yang terlalu rapat: header memakai struktur page-heading/eyebrow/h1/intro yang sama, panel memakai margin 20px/padding 22px, tabel memakai elemen table/th/td sehingga mengikuti padding tabel global.
- Portofolio menampilkan placeholder tombol, dua kartu saldo dan tabel 9 kolom; Data Saham menampilkan tab, pencarian dan tabel; dashboard memiliki kartu/chart dengan ruang sesuai fungsi. Sidebar asli tidak diubah.
- Diff check dijalankan; browser/responsif/dark-light dan test otomatis belum dijalankan.


## 2026-11-28 - Perjelas konfirmasi hapus transaksi

- Dialog memakai Pembelian/Penjualan, jumlah lot/saham dan harga rupiah. Memperjelas transaksi dihapus permanen, saldo/posisi dikembalikan dan hanya catatan penghapusan audit yang tersimpan tanpa ikut perhitungan.
- Diff check dijalankan; test/build dan browser tidak diulang untuk perubahan teks.


## 2026-11-28 - Ringkas dialog hapus transaksi

- Menghapus penjelasan audit dari dialog konfirmasi sesuai permintaan; teks hanya menjelaskan transaksi dihapus dan saldo/jumlah saham dikembalikan. Perilaku backend tetap sama.
- Diff check dijalankan; test/build dan browser tidak diulang untuk perubahan teks.


## 2026-11-28 - Ringkas toast hapus transaksi

- Toast sukses penghapusan hanya menampilkan Transaksi dihapus. Toast memakai backdrop false dan container kecil di pojok kanan atas tanpa blur/background/pointer blocking halaman. Lebar maksimum 320px, padding ringkas, ikon 20px dan teks-xs; konfirmasi tetap dialog terpisah.
- Diff check dijalankan; test otomatis dan browser belum dijalankan.


## 2026-11-28 - Koreksi ukuran toast yang masih melebar

- Menghapus aturan ukuran toast yang bertumpuk dan menggantinya dengan satu blok khusus body.swal2-toast-shown di style.css. Container dan popup memakai width max-content, max-width 320px/viewport, padding 10px/12px, grid ikon20px/teks/tutup18px; ukuran modal tidak ikut berlaku. SweetAlert toast width auto disetel eksplisit.
- Toast singkat mengikuti lebar teks; teks panjang dapat membungkus. Diff check dijalankan; pemeriksaan browser dan test otomatis belum dijalankan.


## 2026-11-28 - Notifikasi hasil aksi global seragam

- Menambah GlobalNotification dengan satu template Vue/Tailwind untuk sukses/gagal/warning/info, warna berbasis token, ukuran mengikuti isi maksimum 320px, close, dismiss otomatis dan pause saat hover/fokus. Tetap satu style.css; dialog konfirmasi memakai SweetAlert, toast hasil aksi memakai komponen Vue agar tidak terkena CSS popup pihak ketiga.
- Menyatukan showToast/showSuccess/showError/showWarning/showInfo dan alias result dialog ke notification service. Mount sekali di App.vue. Satu notifikasi aktif; API lama tetap Promise yang selesai saat notifikasi ditutup.
- InstallApiNotifications memberi feedback seragam pada mutasi API same-origin, dengan opt-out globalNotification=false. Pesan spesifik manual menggantikan fallback otomatis (debounce/revision), mutasi beruntun memakai hasil terakhir. Status 400/409/422/429 menjadi warning, kegagalan lain error; AbortError tidak memunculkan notifikasi. Endpoint login/logout/preview/evaluasi tidak memunculkan sukses CRUD generik.
- Validasi form native juga memberi warning global sekali pada field pertama. Styling toast SweetAlert lama dihapus agar tidak bertumpuk. Dialog konfirmasi tidak berubah.
- Build berhasil sebelum pembersihan terakhir; diff check diperiksa. Test otomatis, integrasi mutasi, deduplikasi dan pemeriksaan browser/dark-light/mobile belum dijalankan karena fase test belum disetujui.


## 2026-11-28 - Notifikasi di kanan atas section

- Memindahkan host GlobalNotification dari body/App ke menu-card AppLayout dan halaman login. Toast berada di kanan atas area konten; wrapper sticky tinggi nol menjaga posisi terlihat saat scroll tanpa mendorong layout. Lebar dibatasi section (maksimum 320px), bukan pojok viewport.
- Service notifikasi dan varian warna tetap global. Diff check dijalankan; test otomatis/browser belum dijalankan.


## 2026-11-28 - Portofolio kosong otomatis hilang setelah hapus transaksi terakhir

- Setelah penghapusan transaksi, backend memeriksa tidak ada transaksi tersisa dan tidak ada posisi saham positif. Jika kosong, portofolio diarsipkan dalam transaksi database yang sama dan response menambahkan portfolio_archived. Saldo tetap masuk agregat saldo user; tidak dibuang bersama daftar saham.
- Retry penghapusan tetap idempotent meskipun portofolio sudah diarsipkan: ownership/lock tetap diperiksa, audit request dibaca sebelum pengecekan status arsip.
- Frontend menutup detail portofolio yang kosong, membersihkan state dan me-refresh tabel/saldo tanpa meminta detail record yang sudah diarsipkan. Pagination mundur jika halaman terakhir kosong.
- Syntax Python dan diff check lolos. Test otomatis/database/browser belum dijalankan karena fase pengujian belum disetujui.


## 2026-11-28 - Pisahkan hapus salah input dan riwayat penjualan

- Sesuai keputusan pengguna, DELETE portofolio kini membatalkan seluruh transaksi efektif: pengembalian total beli+fee dan penarikan hasil jual bersih dihitung Decimal, saldo/posisi dikoreksi atomik di bawah lock pengguna/portofolio, lalu riwayat transaksi, posisi dan trailing portofolio dihapus. Pasangan transaksi yang sudah dibalik tidak dikoreksi dua kali. Operasi ditolak bila pembatalan hasil penjualan menyebabkan saldo global negatif.
- Setoran/penarikan/dividen serta transfer internal merupakan ledger saldo user yang independen; tetap dipertahankan. Record portfolio lama disembunyikan dengan arsip dan dipertahankan sebagai atribusi saldo/audit, sehingga dana user tidak hilang dan tidak memerlukan tabel/migrasi baru. Tidak menghapus data pengguna pada sesi ini; perubahan berlaku ketika pemilik memilih Hapus dan mengonfirmasi.
- Endpoint list menambah query view=all|active|history (default all menjaga caller lama). View active mengecualikan posisi yang habis dijual; history menampilkan portofolio habis dijual dengan lot terjual, total biaya pembelian, hasil jual bersih, realized P/L, tanggal jual UTC yang ditampilkan WIB. Penjualan parsial tetap aktif. Histori finansial memerlukan portfolio.view dan tidak meminta data pasar.
- UI menambah tab Portofolio aktif/Riwayat portofolio, otomatis memilih Riwayat setelah seluruh saham dijual, dan menghapus pesan lama yang menyatakan riwayat salah input tetap tampil.
- Warna P/L disatukan melalui profitColor: positif hijau --market-up, negatif merah --market-down, nol netral. Berlaku untuk nominal/persentase aktif, riwayat portofolio, riwayat penjualan dan ringkasan analisis; utility important mencegah warna tertimpa CSS tabel.
- Menambah regression cases database test khusus (penjualan parsial/penuh, isolasi user, idempotensi, refund reversal tanpa duplikasi, penolakan saldo negatif) dan menyesuaikan ekspektasi delete pada test lama. Test tidak dijalankan karena fase pengujian belum disetujui. Syntax Python, frontend build dan diff check diperiksa; pemeriksaan browser/dark-light/mobile dan integrasi database masih tertunda.


## 2026-11-28 - Total/sisa/terjual, gabung pembelian simbol sama, dan loading tidak mengganggu

- Tabel aktif dan riwayat menampilkan Total lot, Lot sisa, Lot terjual. API menambah bought_quantity/sold_quantity/remaining_quantity: total beli dan jual dihitung dari transaksi efektif (bukan reversal/pasangan yang sudah dibatalkan), sisa dari posisi aktif. Formatter lot menggunakan BigInt, termasuk pecahan lot historis. API non-market juga menyediakan jumlah karena merupakan data pribadi pemilik, bukan data pasar.
- Kompatibilitas frontend hanya mengambil detail/riwayat berpaginasi ketika field tambahan belum ada; tidak menebak total lot dari posisi tersisa. Maksimum empat portofolio diproses paralel, tanpa request provider tambahan.
- Menambah POST /api/v1/portfolios/purchases (TradeInput, hanya BUY). Operasi atomik memilih posisi aktif dengan simbol sama untuk user, atau membuat record baru bila belum ada. Lock pengguna, pengurangan saldo, penambahan posisi/cost basis, request-id dan pencatatan trade berada di transaksi yang sama. Setiap pembelian tetap menjadi riwayat sendiri; rata-rata beli mengikuti cost basis tertimbang termasuk fee. Pembelian setelah seluruh saham dijual membuka siklus baru agar riwayat lama tetap utuh. Tidak menambahkan tabel atau field broker.
- Idempotensi pembelian menggunakan audit yang bertahan setelah koreksi; retry transaksi yang telah dihapus/dibatalkan ditolak, bukan membuat pembelian kembali. Saldo tidak cukup melakukan rollback termasuk record portofolio baru. Endpoint lama tetap tersedia; UI Tambah saham memakai endpoint atomik, menggantikan pembuatan portofolio dan pembelian dua langkah.
- Diagnosis read-only menemukan nol kelompok simbol aktif duplikat; tidak menjalankan migrasi atau penggabungan historis terhadap data pengguna.
- Menghapus overlay GlobalLoading dan teks Memuat data yang menutupi halaman saat interaksi. Tracker loading menghitung seluruh request API awal (termasuk request lama dengan globalLoading=false) dan pembacaan response; App menunggu request, font, serta nextTick sebelum menampilkan halaman awal. Setelah siap, klik/ubah/hapus tidak menutupi halaman atau mengganti seluruh konten dengan skeleton. Loading lokal/busy state tetap berlaku. Styling overlay tidak terpakai dibersihkan dari style.css.
- Menambah regression cases untuk jumlah lot, pembelian berulang, rata-rata tertimbang, isolasi user, pembelian bersamaan/retry, siklus baru setelah jual penuh dan rollback saldo tidak cukup. Test tidak dijalankan karena fase pengujian belum disetujui.


- Detail Portofolio kini mengambil detail/ledger/audit serta halaman awal riwayat beli dan jual dalam satu Promise.all, lalu menampilkan state ready sekaligus. PortfolioTransactions memakai prefetched tradeHistory dari parent agar tidak muncul loading susulan/setengah data setelah klik baris; caller lain tetap mendapat fallback pemuatan mandiri.


- Skeleton Portofolio ikut diperbarui untuk dua tab dan tabel aktif 11 kolom (termasuk tiga kolom lot). Sidebar asli tidak diubah.


- Validasi akhir: npm run build berhasil (1826 modul), syntax Python/JavaScript dan diff check lolos. Test integrasi/concurrency/database serta pemeriksaan browser/responsif tetap belum dijalankan; tidak mengklaim perilaku runtime teruji.


## 2026-11-28 - Buka/tutup form memakai data yang sudah dimuat

- Menemukan form transaksi di-remount oleh v-if dan cache harian hanya hidup per instance, sehingga tanggal/daftar saham diminta ulang. Form Tambah saham kini lazy-mount sekali lalu v-show untuk buka/tutup; state form tetap ada sampai simpan berhasil/reset versi.
- Menambah queryCache memori dengan penggabungan in-flight request, TTL, clone per consumer, batas 128 entry, invalidasi versi dan penolakan response lama setelah invalidasi. Tidak menyimpan data pribadi ke localStorage.
- Cache service Portofolio (60 detik) dibersihkan setelah mutasi berhasil; snapshot detail (maksimum 20) menggunakan versi cache yang sama agar buka kembali langsung menampilkan data tanpa request/loading ulang. Halaman awal BUY/SELL diambil dari ledger yang sudah lengkap (<20 rows), tidak meminta ulang dua endpoint yang isinya sama; ledger besar tetap berpaginasi.
- Tanggal/page/hari BEI berbagi cache 5 menit di service dan useTradeMarket dapat mengisi refs langsung dari data yang tersedia. Import commit dan refresh eksplisit Data Saham menginvalidasi market/valuasi; gagal request tidak disimpan.
- Login/logout/perubahan autentikasi, clear session, force profile refresh dan kegagalan 401/403 membersihkan cache, termasuk respons in-flight agar tidak masuk ke sesi berikutnya. Semua authorization tetap di backend.
- Menambah regression cases cache untuk deduplikasi, isolasi salinan data, invalidasi response lama, pergantian sesi, TTL dan retry error. Test belum dijalankan karena fase pengujian belum disetujui.


- Validasi akhir perubahan cache: build frontend berhasil (1827 modul), JavaScript syntax dan diff check lolos. Cache dibersihkan sebelum dan sesudah mutasi autentikasi agar request dari masa transisi sesi tidak tersimpan. Regression tests cache belum dijalankan; request count dan tampilan browser belum diverifikasi langsung.


## 2026-11-28 - Reuse data seluruh menu

- Menambahkan transport API cache global pada seluruh service same-origin: GET JSON dan POST query murni Screener/Risk dengan parameter/body sama dideduplikasi dan dipakai ulang selama sesi. Respons error/invalid JSON/non-JSON/no-store/file besar tidak disimpan; respons independen untuk setiap consumer. Auth me/profile dan readiness tetap ke backend. Cache memori terbatas 128 entry, bukan localStorage; default tanpa TTL otomatis sesuai permintaan load sekali sampai invalidasi/refresh/eviction.
- Mutasi POST/PUT/PATCH/DELETE selalu dikirim; invalidasi mengikuti domain/dependensi (market ke valuasi/registry/status, portofolio ke saldo/notifikasi/risk, paper, setting sumber, admin, dll.). Preview impor dan query Screener/Risk tidak dianggap penyimpanan dan tidak memicu toast Data disimpan. Hanya perubahan tema tidak membuang cache harga/portofolio.
- Seluruh 16 menu menggunakan CachedMenuPage/KeepAlive (maksimum 20 halaman). State dan data tetap ada saat pindah menu; aktivasi ulang hanya membuat ulang halaman yang dependensi datanya berubah. Halaman cache valid tidak menampilkan skeleton awal lagi. Keluar akun membuang layout beserta semua halaman cache; versi sesi mencegah respons lama masuk ke akun baru.
- Menambahkan Perbarui data halaman di header untuk invalidasi dan reload eksplisit. Tombol refresh Dashboard, Berita, Analisis Pasar dan Data Saham tetap memaksa data baru. Profile/theme store memperhatikan versi cache agar refresh tidak memakai preferensi Pinia lama.
- Dropdown tanggal/select serta dialog saham ditutup ketika halaman dinonaktifkan agar overlay tidak tertinggal saat KeepAlive. Input sandi Akun dibersihkan ketika meninggalkan halaman; data profil/sesi tetap reusable.
- Notifikasi tidak diminta ulang hanya karena membuka popover. Pembaruan WebSocket/pemulihan koneksi tetap mengambil data baru; polling 30 detik hanya fallback ketika WebSocket tidak tersambung, bukan bersamaan dengannya. Perubahan notifikasi yang benar-benar terdeteksi menginvalidasi cache terkait.
- Menambah regression cases transport cache lintas query, mutasi, POST read-only, auth/no-store/fresh bypass, error paralel dan pergantian sesi; juga kesiapan halaman berdasarkan dependensi. Test belum dijalankan karena fase pengujian belum disetujui.


- Pemeriksaan statis cakupan router: 16/16 menu memiliki pemetaan dependensi cache. JavaScript syntax dan diff check lolos. Notifikasi sementara dibersihkan saat clear session; respons data lama dan halaman KeepAlive tidak dibawa ke akun berikutnya. Regression tests transport/page cache ditulis namun belum dijalankan. Pemeriksaan jumlah request aktual, browser, tema dan breakpoint belum dijalankan.


- Build akhir setelah integrasi cache seluruh menu berhasil: 1830 modul. Tidak menjalankan test suite atau mengklaim pengukuran Network/browser sudah dilakukan.



## 2026-11-29 - Hapus kalkulator pada detail Portofolio

- Portfolio.vue menghapus trailing calculator, input sumber/hitung valuasi, Portfolio Intelligence, performa dan risiko historis beserta state, handler, dan request khususnya. Bagian detail berganti judul menjadi Posisi dan catatan; harga BEI, posisi tercatat, transaksi dan audit tetap tersedia.
- Penghitungan saldo/ledger backend dan P/L daftar portofolio tetap mengikuti perilaku yang ada; tidak mengubah API, database, atau data pengguna. Komponen trailing tetap dipakai Paper Trading.
- Validasi: npm.cmd run build berhasil (1830 modul); git diff --check untuk Portfolio.vue berhasil. Test tidak dijalankan karena belum ada persetujuan eksplisit; pemeriksaan browser, tema dan responsive belum dilakukan. PROJECT_CONTEXT.md tidak ditemukan pada lokasi acuan maupun pencarian file di direktori induk.


## 2026-11-29 - Perbaikan retry dan error pada menu utama

- PortfolioTransactions.vue menyimpan retryOffset per tab BUY/SELL agar Coba lagi memuat halaman yang gagal, bukan offset terakhir yang berhasil.
- shared/fundamental.js menambahkan fundamentalAsOf untuk konversi datetime-local presisi menit/detik ke UTC dengan zona WIB eksplisit. services/market.js memakai helper untuk ketiga endpoint fundamental; Fundamental.vue menyesuaikan tampilan waktu dan input presisi detik. Tampilan waktu tetap memakai formatter toleran input invalid.
- Dashboard.vue membersihkan pesan error profil saat pemuatan ulang. Stocks.vue membedakan respons 403 daftar tanggal dari error umum dan membuang penanda tanggal lama; MarketDatePicker.vue menampilkan permission-denied state.
- Tidak mengubah kontrak API, authorization backend atau database. Screener tidak diubah karena review sebelumnya belum menemukan bug yang terbukti.
- Build frontend berhasil (1830 modul); diff perubahan sesi ditinjau. Test suite dan pemeriksaan browser/dark-light/responsive belum dijalankan karena fase pengujian belum disetujui. Tidak tersedia script lint/formatter/typecheck terpisah pada konfigurasi proyek.


## 2026-11-29 - Audit dan pengujian lima menu setelah izin eksplisit

- Pengguna menyetujui pengujian Portofolio, Screener, Fundamental, Dashboard dan Data Saham. Menjalankan node --test tests/*.test.js: 33 test lulus, termasuk 9 regression tests baru pada main-menu-logic.test.js dan menu-components.test.js. Test komponen mengeksekusi setup SFC asli dengan compiler Vue dan mock service, bukan browser/DOM penuh.
- Ditemukan cache seluruh menu selalu terhapus oleh loadProfile(true) saat navigasi. stores/session.js kini tetap mengambil profil terbaru saat force, tetapi hanya membuang cache jika identitas atau himpunan permission berubah. Backend tetap memeriksa authorization. Regression test memeriksa reuse untuk profil sama dan invalidasi ketika permission/identitas berganti.
- Memperbaiki impor .js pada service/shared/store yang diakses test Node. Bei-eod tests kini membersihkan cache antar kasus dan sebelum simulasi perubahan respons sehingga mock tidak saling mencemari.
- Backend tanpa database: 26 test terpilih lulus untuk route EOD/issuer, parsing impor, batas perhitungan risiko/indikator, dan test_main_menu_logic.py baru (validasi/rentang harga, batas pagination 0/50/51, serialisasi Decimal dan null Screener). Proses memakai environment test dengan URL dummy port 1, bukan database aplikasi.
- Run backend awal menghasilkan 22 lulus dan 11 gagal pada test_signal_boundaries_and_missing_values / test_signal_exact_score_boundaries di test_validation_risk_edges.py. Semua gagal pada fixture tanpa close_price (KeyError sebelum assertion sinyal). Tidak mengubah business logic sinyal atau menyesuaikan assertion untuk membuatnya lulus. Pada run terpilih terakhir 11 kasus ini dikecualikan secara eksplisit; kegagalan awal tetap belum diselesaikan.
- Konfigurasi TEST_DATABASE_URL terisolasi belum tersedia. Test ledger/concurrency/isolasi pengguna berbasis database belum dijalankan; tidak melakukan migrasi, setup database, atau mutasi data pengguna. Pengujian browser end-to-end, tema dan breakpoint juga belum dilakukan. Hasil ini tidak membuktikan seluruh lima menu bebas bug.


## 2026-11-29 - Rapikan input dan uji Kalkulator Risiko

- Risk.vue memakai grup modal/harga, batas posisi, dan fee/slippage dengan grid 1/2/4 kolom serta design tokens dan BaseInput/BaseButton yang ada. Persentase menggantikan input fraksi pada tampilan; nilai awal tetap ekuivalen (1%, 20%, 0.15%, 0.25%, 0.1%). Hasil memakai formatter rupiah, anggaran alokasi, pesan nol lot, dan tombol Reset.
- shared/riskInput.js memvalidasi batas sesuai schema backend dan mengubah persen ke fraksi enam desimal memakai BigInt. Nominal tetap string, koma/titik desimal didukung, pemisah ribuan tidak diterima. API dan business logic Risk Engine tidak berubah.
- composables/useRiskCalculator.js memisahkan state/request dari view; menolak submit ganda, tidak mengirim input invalid, menghapus hasil/error lama saat edit, dan mengabaikan response yang parameternya sudah berubah. Ada loading, invalid, error, permission-denied dan ready states.
- tests/risk.test.js: 5 test baru lulus untuk konversi/validasi, kas nol, integer, stop, submit ganda, respons lama, denial/recovery dan reset. Seluruh frontend node --test tests/*.test.js: 38 lulus.
- tests/test_risk_calculator_unit.py: 23 test lulus untuk hitungan nominal yang diketahui, seluruh limiting factors, nol lot, fee/slippage, batas schema, invariants dan route 401/403/origin/422/sukses dengan auth mock. Proses memakai URL test dummy port 1; tidak menghubungi database aplikasi atau provider. Test integrasi akun/database asli belum dijalankan karena database test belum dikonfigurasi.
- Build frontend berhasil (1832 modul); syntax JavaScript dan diff diperiksa. Pengujian browser, dark/light dan viewport mobile/tablet/laptop/desktop belum dilakukan; responsive grid ditinjau dari kode. README dan arsitektur diperbarui. Tidak menambah dependency atau melakukan migrasi.


## 2026-11-29 - Perjelas nama dan label Hitung Jumlah Lot

- Mengganti judul halaman, sidebar dan router menjadi Hitung Jumlah Lot; label modal/harga/batas rugi disederhanakan. Fee, slippage dan saham per lot masuk Pengaturan lanjutan yang dapat dibuka; otomatis terbuka saat validasi gagal agar input dapat diperbaiki. API, nilai default dan rumus tetap sama.
- Menolkan margin/padding legend dan menetapkan text-left agar judul kelompok sejajar dengan input. Validasi build dan test frontend Risiko dijalankan; pemeriksaan visual browser belum dilakukan.

- Catatan hasil Hitung Jumlah Lot diringkas: estimasi memakai biaya/selisih harga tetap, belum memperhitungkan portofolio/kondisi pasar, dan kerugian aktual bisa lebih besar. Perubahan teks saja; diff check dijalankan, test/build tidak diulang.


## 2026-11-29 - Latihan Trading dan kembalikan nama Kalkulator Risiko

- Atas permintaan pengguna, sidebar/router/judul risiko kembali menjadi Kalkulator Risiko, dengan label input sederhana tetap dipertahankan. Paper Trading berganti nama tampilan menjadi Latihan Trading; route /paper dan kontrak backend tetap sama.
- Paper.vue merapikan akun, posisi, transaksi dan histori memakai grid responsive, design tokens dan formatter rupiah. Form akun dibuka dengan tombol; pengaturan teknis masuk lanjutan. Persen menggantikan fraksi di tampilan, jumlah lot dikonversi sesuai lot_size akun, nominal menerima titik/koma desimal tanpa pemisah ribuan. Harga manual dan alat trailing tetap tersedia di bagian tambahan. Tidak ada order nyata.
- usePaperTrading.js memisahkan alur dari view: version guard untuk daftar/detail, menolak respons lama, retry halaman detail yang gagal, lock busy sebelum dialog, payload/account snapshot sebelum konfirmasi, serta pencegahan submit/pembuatan akun ganda ketika sedang diproses. Request UUID transaksi gagal tetap disimpan per akun/payload agar retry identik tidak menggandakan transaksi, termasuk setelah membatalkan dialog payload berbeda. Endpoint pembuatan akun belum punya idempotensi backend; timeout pembuatan akun tetap memerlukan pemeriksaan daftar sebelum mencoba ulang.
- shared/paperInput.js memvalidasi nama, nominal, persen, lot bulat, lot_size, batas jumlah saham, stop di bawah beli dan posisi jual. Perhitungan finansial, fee/slippage, otorisasi dan isolasi backend tetap memakai implementasi yang ada.
- Menambah 10 regression tests pada tests/paper.test.js: konversi/validasi, lot_size khusus, perpindahan akun cepat dengan respons sukses/gagal lama, retry histori, lock/snapshot konfirmasi, cancel, klik ganda, list pagination dan UUID retry. Seluruh frontend terakhir: 48 lulus.
- Backend tanpa database: 24 test lulus (test_paper_risk_engine_accounts_for_fees_and_slippage serta 23 test_risk_calculator_unit). Proses memakai URL test dummy port 1; tidak menjalankan test_paper integrasi/concurrency database karena lingkungan test belum tersedia. Build dan diff check diperiksa. Browser, tema, breakpoint dan alur pengguna end-to-end belum diperiksa.

- Memperbaiki border dropdown Beli atau jual: reset global button border:0 menimpa utility berlayer. Menambahkan aturan dasar trigger BaseSelect pada stylesheet bersama dengan token --line; hover/focus/error tetap mengikuti state komponen. Build diperiksa; perubahan CSS saja, test logika tidak diulang. Pemeriksaan browser belum dilakukan.


## 2026-11-29 - Konsistensi kontrol global

- BaseInput/BaseButton/BaseSelect/MarketDatePicker memakai ui-control, dengan ukuran/font/padding/radius/state dasar dari style.css dan token --control-*. Compact 26px khusus tombol, standar 32px, multiline minimum 64px. Tidak menambah dependency.
- Layer theme/base/components/utilities dinyatakan eksplisit; geometry komponen diprioritaskan atas utility lama. Membersihkan override PortfolioTradeForm/PositionTrailing/Portofolio/Screener/filter Stocks dan panah dropdown khusus Stocks. Native checkbox, ikon dan kalender tetap khusus. Border dropdown kini ditangani baseline bersama.
- 48 test frontend lulus; build akhir berhasil (1834 modul); diff check diperiksa. tests/control-styles.browser.mjs lulus pada 8 kombinasi light/dark dan viewport tepat 375/768/1366/1920px, masing-masing 45 kontrol dari komponen asli yang dirender SSR dan CSS hasil build di Edge. Memeriksa border, geometry, font/padding/radius antar konteks, disabled/error, textarea dan tombol tabel.
- Browser harness tidak memakai akun/data aplikasi; belum menggantikan pemeriksaan alur halaman serta interaksi popup end-to-end.


## 2026-11-29 - Caps Lock, tampilkan password dan tombol login

- AuthForm.vue menambah indikator Caps Lock berbasis getModifierState pada focus/keydown/keyup password dan konfirmasi; indikator dibersihkan saat blur. Tombol mata memakai BaseButton type=button, label aksesibel, aria-pressed dan ikon Lucide yang sudah tersedia. Password tetap tersembunyi secara default; status tampil/Caps Lock direset saat submit, pergantian mode, busy atau user. Nilai password tetap dikelola parent melalui emit dan tidak dicatat ke log.
- Tombol Masuk/Daftar menjadi primary selebar form, tombol ganti mode secondary di bawahnya dengan gap seragam. Email/password/konfirmasi memakai label terhubung dan margin input dirapikan agar ikon sejajar. Kontrol tetap memakai komponen/token global; tidak mengubah API/autentikasi.
- Menambah regression test Caps Lock on/off, field konfirmasi, event tanpa dukungan modifier, blur dan reset visibility saat submit. Seluruh frontend: 49 test lulus; build dan diff diperiksa. Pemeriksaan browser/keyboard fisik/mobile belum dilakukan.

- Ikon tampil/sembunyikan password dipindahkan ke dalam sisi kanan input login/konfirmasi. Menggunakan pola bersama input-with-action di style.css, reservasi padding teks dan tombol BaseButton aksesibel tanpa border tambahan; indikator Caps Lock tetap tersedia. Build dan test komponen login diperiksa; belum melakukan pemeriksaan browser khusus perubahan ini.

- Peringatan Caps Lock login/konfirmasi memakai warna teks --error, latar dan border tipis dari token tema pada stylesheet bersama agar terlihat dalam light/dark. Perubahan styling saja; build dan diff diperiksa, test logika tidak diulang.

- Sesuai koreksi pengguna, Caps Lock memakai teks merah kecil (0.7rem) dengan jarak 4px di bawah input; kotak/latar/border dihapus.

- Warna Caps Lock diganti ke amber/kuning warning memakai token --action-edit yang juga dipakai notifikasi warning; ukuran kecil tanpa kotak tetap. Diff check dijalankan; build/test tidak diulang untuk perubahan warna saja.


## 2026-11-29 - Tooltip kanan sidebar

- Nama menu tampil di kanan sidebar pada hover/fokus keyboard, baik sidebar lebar maupun ringkas. Tooltip memakai Teleport/body dan posisi fixed agar tidak terpotong overflow sidebar; lebar dibatasi viewport. Native title dihapus untuk menghindari tooltip ganda; aria-label/describedby dan role tooltip disediakan. Tooltip ditutup saat blur, pointer keluar, klik, pergantian rute, resize, scroll dan Escape. Styling mengikuti token light/dark pada style.css. Build/diff diperiksa; interaksi browser belum diverifikasi.


## 2026-11-29 - Rapikan Market Intelligence untuk impor BEI EOD

- MarketIntelligence.vue menghapus meter/request kuota Api.co.id, form trading plan ATR dan grafik historis provider lama. Label konfigurasi ALL BEI/Balanced/night yang tidak membuktikan kesiapan pipeline dihapus. Sumber halaman dinyatakan BEI EOD/historis, tanggal awal dari daftar impor BEI terbaru, date picker global digunakan. Tombol refresh juga mengambil ulang tanggal impor. Tidak memanggil provider atau menjalankan publikasi sinyal.
- Sinyal, coverage dan market breadth diminta dengan source=bei.public.eod. API signals/coverage menambah query source opsional tanpa mengubah default caller lama. list_signals memfilter source sebelum ranking/pagination; market_coverage membatasi sinyal serta kedua cabang union harga dan agregasi sumber. Backend authorization tetap berlaku; tidak mengubah schema/database atau menghapus riwayat provider lama.
- Menghapus kartu SMA/regime dan kolom confidence yang tidak didukung untuk ringkasan BEI. State kosong menjelaskan impor harga tidak otomatis mempublikasikan sinyal; tidak mengganti sumber secara diam-diam jika hasil BEI belum ada. Menambahkan version guard agar respons filter lama tidak menimpa data terbaru.
- Test frontend sebelumnya 51 lulus, ditambah test transport source/date ketiga endpoint lulus. Backend tests/test_intelligence_source.py: 3 lulus dengan mock (query params/SQL scope, route dan kompatibilitas tanpa source). Build/diff diperiksa. Database test, data snapshot nyata, dan browser end-to-end belum diverifikasi.


## 2026-11-29 - Samakan refresh, tabel dan layout Market Intelligence

- Tombol refresh Dashboard, Analisis Pasar, Berita, Data Saham, ringkasan BEI serta toolbar semua menu memakai BaseButton primary dengan teks Perbarui/Memuat... tanpa variasi ikon/gaya khusus. Handler/invalidation masing-masing tetap sama.
- Menghapus padding luar clamp 18-30px dan override mobile khusus Market Intelligence; header mengikuti page-heading. Tabel memakai market-table-wrap yang sama dengan Data Saham (font 0.78rem, padding sel global 6px 12px, scroll internal). Membersihkan aturan table-layout/font lama dan selector tersisa agar tidak menimpa standar.
- Menambahkan BasePagination setelah pencarian tidak menemukan komponen pagination yang tersedia. Digunakan untuk sinyal BEI, memakai tombol global, nomor halaman aktif, halaman sebelumnya yang diketahui dan satu halaman berikutnya hanya jika has_more. Tidak menebak total halaman.
- MarketDatePicker popup dipindah ke body dengan Teleport/fixed, lebar/posisi dibatasi area app-content dan viewport serta flip vertikal. Focusout mempertimbangkan trigger dan popup, klik luar/Escape/scroll luar/resize menutup, scroll internal tidak menutup. Ini menghindari overlap ke sidebar dari align-right popup lama dan tidak terpotong overflow tabel/card.
- Menambahkan kartu Ringkasan data BEI: tanggal acuan, tanggal data tersimpan terbaru, waktu impor WIB, jumlah saham dengan pembanding (naik/turun/tetap). Semua memakai response yang sudah dimuat; data yang belum ada tetap kosong, tanpa request provider tambahan.
- 53 test frontend lulus (termasuk pagination dinamis). Build/diff diperiksa. Pemeriksaan browser end-to-end untuk popup dan layout baru belum dijalankan; test komponen bukan bukti verifikasi visual seluruh menu. Tidak ada perubahan database/API pada tahap ini.


## 2026-11-29 - Data Saham sebagai acuan tabel Market Intelligence

- Memakai panel dan aturan tabel bersama langsung: collapse, font 0.78rem, padding 6px/12px, border bawah, alignment dan nowrap; detail terbuka tetap dapat wrap. Sebelumnya panel Market Intelligence tidak memiliki kelas panel sehingga sebagian aturan tabel global tidak terpasang.
- Mengganti tombol besar di kolom alasan dengan teks ringkas; detail diakses lewat kode saham seperti Data Saham dan klik baris. Nama emiten dipindah ke detail untuk menjaga tinggi baris. Pagination berbagi kelas table-pagination dengan Data Saham (gap6px, min-width34px, scroll internal). Tidak mengubah data atau request. Build/test diperiksa; belum verifikasi visual browser khusus halaman ini.


## 2026-11-29 - Pisahkan tanggal analisis dan tanggal harga Market Intelligence

- Diagnosis read-only: BEI memiliki 218 sesi (2026-01-02 sampai 2026-11-27), 965 simbol; 945 snapshot BEI lama bertanggal analisis 2026-11-27 masih menyatakan 19 observasi. Histori lengkap memiliki fetched_at 2026-11-28, sesudah snapshot tersebut. Dengan cutoff 2026-11-27, BBCA memiliki 0 sesi eligible; cutoff analisis sekarang memiliki 218 sesi. Tidak menghapus/memalsukan fetched_at untuk melewati guard historis.
- MarketIntelligence.vue kini membuka/reset filter ke tanggal analisis hari ini Asia/Jakarta, bukan tanggal harga/impor terbaru. Calendar tidak lagi menandai tanggal harga sebagai tanggal publikasi analisis. Kartu/kolom tetap memisahkan tanggal analisis, tanggal data dan waktu impor; detail menampilkan created_at hasil. Tombol Perbarui dijelaskan sebagai reload snapshot tersimpan, bukan publikasi.
- CLI publish_market_intelligence default ke source BEI EOD jika tidak ada --source; override eksplisit masih kompatibel. Engine/backtest cutoff point-in-time tidak dilonggarkan. Publikasi BEI saat ini dijalankan melalui CLI atas permintaan pengguna; snapshot lama dipertahankan, tanpa mutasi ledger/portofolio atau panggilan provider.
- 53 test frontend lulus; 5 test backend terkait lulus, termasuk penggunaan 218 observasi untuk analisis sekarang, penolakan histori yang belum tersedia pada tanggal lampau, serta default sumber CLI. Build dan diff check lulus. Pemeriksaan sampel read-only sebelum publikasi: BBCA/AADI BUY, TLKM HOLD dari harga 2026-11-27. Hasil penuh publikasi dicatat setelah proses selesai.

- Publikasi BEI selesai dan dicocokkan kembali melalui SELECT read-only: snapshot analisis 2026-11-29 memuat 945 emiten (BUY 158, HOLD 562, SELL 121, NO SIGNAL 104), seluruhnya bertanggal harga 2026-11-27. Semua 104 NO SIGNAL tersisa memiliki alasan indikator volume_ratio_20 belum tersedia. Snapshot 2026-11-27 tetap 945 baris; tidak dihapus/ditulis ulang. CLI tidak menghubungi provider atau menulis ledger keuangan.

- Filter sinyal Market Intelligence dirapikan menjadi grid responsive dengan dua field berlabel terpisah dan tombol reset sejajar bawah. Menghindari label-grid/override flex lama intelligence-filters; kontrol tetap komponen global. Build/diff diperiksa, tampilan browser belum diverifikasi.


## 2026-11-29 - Tombol Hitung analisis BEI

- Header Market Intelligence menambah tombol Hitung analisis BEI, terpisah dari Perbarui. Tombol tersedia bagi role.manage (izin sama dengan impor BEI); API memeriksa izin di backend dan Origin. Tidak memberi akses publikasi global pada semua market.view.
- POST /api/v1/market-intelligence/publish menghitung tanggal hari ini WIB memakai source BEI EOD tetap; tidak menerima tanggal/sumber bebas, tidak memanggil provider, tidak membuat order. Menggunakan publisher yang sudah ada dan mengembalikan tanggal, jumlah emiten serta hitungan hasil. Advisory lock PostgreSQL lintas worker API menolak publikasi paralel (409), memakai autocommit untuk koneksi guard dan dilepas pada sukses/gagal. CLI langsung belum memakai guard endpoint ini. Tidak ada migration atau pengubahan permission database.
- Frontend menampilkan status beberapa menit, mencegah klik ganda, menampilkan error/summary, menginvalidasi cache dan memuat hasil tanggal publikasi setelah sukses. Request publikasi bukan cached query dan tidak memicu toast umum penyimpanan. Proses sinkron HTTP dapat berlangsung beberapa menit; jika koneksi putus, perbarui hasil sebelum mencoba ulang karena transaksi server bisa tetap selesai.
- 55 test frontend lulus. 9 test backend terkait lulus dengan mock: Origin, 401/403, izin pengelola, sumber/tanggal tetap, lock 409 dan cleanup error/sukses. Build/diff lulus. Backend lokal dicek lewat OpenAPI (endpoint tersedia) dan POST tanpa sesi menghasilkan 401 tanpa menjalankan publikasi. Tidak menjalankan ulang kalkulasi seluruh emiten pada test ini; pengujian browser klik tombol dengan sesi dan database test belum dilakukan.

- Sesuai permintaan pengguna, tombol Perbarui data halaman pada navbar dihapus beserta import yang tidak dipakai. Tombol Perbarui pada halaman tetap tersedia. Build/diff diperiksa; test logika tidak diulang untuk penghapusan tombol ini.

- Memperbaiki indent kartu Sinyal saham: menghapus padding internal tambahan header, filter, pagination dan empty/loading state. Semua mengikuti satu padding panel global sehingga judul/filter/tabel/pagination rata kiri. Build/diff diperiksa; tidak mengubah logika/data.


## 2026-11-29 - Batas publikasi BEI satu kali sehari WIB

- Guard dipindah ke jalur publish_daily untuk API/CLI/scheduler BEI. PostgreSQL advisory lock melindungi pemeriksaan hasil yang sudah tersimpan dan publikasi; jika market_signal BEI untuk tanggal analisis sudah ada, ditolak 409 tanpa overwrite. Transaksi gagal rollback tetap dapat dicoba ulang. Tidak menghapus snapshot lama atau mengubah fetched_at.
- GET publication-status dengan market.view dan Cache-Control no-store menyediakan status tanggal hari ini. Frontend memuat status tanpa cache dan menonaktifkan tombol dengan label Sudah dihitung hari ini.
- 56 test frontend dan 10 test backend terkait lulus; build/diff diperiksa. Verifikasi database aktual: status hari ini published=true,total=945; pemanggilan ulang ditolak 409 sebelum kalkulasi, tidak menambah/mengubah hasil. Integrasi concurrency database test belum dijalankan.
- Pengguna kemudian mempertanyakan pertumbuhan snapshot dan mengusulkan query/penyimpanan hasil terkini. Belum mengubah skema atau menghapus histori; model penyimpanan masih snapshot per tanggal sampai desain penggantinya diputuskan.


## 2026-11-29 - Hasil analisis BEI terkini tanpa pertumbuhan snapshot harian

- Atas instruksi pengguna, hasil BEI kini disimpan di market_signal_current, unik (symbol,source). Publisher BEI upsert baris yang sama termasuk signal_date, bukan insert snapshot harian baru; histori harga BEI tetap utuh. Publikasi non-BEI lama tetap kompatibel.
- Menambah migration 036_current_market_signal (dari 035): tabel baru menyalin struktur/constraints/identity sinyal, unique symbol/source dan index tanggal; seed hasil BEI terbaru dari snapshot lama. Tidak menghapus tabel/data lama. Downgrade menyalin current kembali ke schema snapshot sebelum melepas tabel baru.
- Sebelum migrasi, membackup 1.890 baris market_signal ke data/backups/market_signal_before_current_20261129T024907Z.json. Migrasi additive 036 diterapkan pada database lokal atas permintaan implementasi pengguna. Verifikasi SELECT: 945 baris current, 945 kunci unik, semuanya analisis 2026-11-29; tabel archive market_signal tetap 1.890 baris.
- GET signals menambah latest=true opsional: membaca current saja, tanpa harus memilih snapshot tanggal harian. Caller lama tetap dapat membaca snapshot legacy dengan filter tanggal (union current+legacy). Coverage mengambil sinyal terbaru hingga tanggal acuan. Frontend memakai latest=true dan menampilkan tanggal analisis sebagai info, bukan filter arsip. Coverage/breadth tetap menggunakan acuan hari ini WIB.
- Status dan guard publikasi harian membaca current; percobaan ulang hari ini terverifikasi ditolak 409 tanpa menghitung ulang. Jalur current tidak menerima tanggal publikasi selain hari ini, mencegah backfill menimpa hasil terkini. Snapshot lama dipertahankan sebagai arsip tetap; tidak menghapus data finansial/personal.
- 57 test frontend dan 11 test backend terkait lulus; build/diff diperiksa. Query aktual current list dan coverage berhasil (coverage 945 sinyal). Test database terisolasi, downgrade aktual dan browser end-to-end belum dijalankan.


## 2026-11-29 - Audit DB dan query global histori BEI

- Audit read-only: bei_eod_summary 209.184 baris dan 209.184 kunci unik (symbol,market_date,source), 965 kode historis/218 sesi, ukuran total sekitar 74 MB termasuk indeks. Master aktif 945 kode; perbedaan kode historis tidak dianggap duplikasi dan tidak dihapus. Current signal 945 baris, arsip 1.890 baris. Tidak ditemukan alasan untuk menghapus histori atau mengemasnya menjadi JSON per saham.
- Constraint unik histori dan current serta indeks tanggal/kode sudah tersedia; dipertahankan. Tidak menambah indeks redundan atau mengubah ledger/personal tables. Audit terstruktur ada di docs/DB_STORAGE_AUDIT_2026-11-29.json.
- Menambah dan menerapkan migration 037_shared_bei_history dari 036: ordinary view bei_price_history membaca satu tabel harga BEI, menyediakan provenance/historical/source_timestamp null secara konsisten. View tidak menyalin data; downgrade hanya melepas view. Tabel asal, semua harga dan arsip tetap utuh.
- app/modules/market/bei_queries.py menjadi pintu query terparameter untuk data saham/date list dan pembacaan indikator: simbol, sumber, rentang tanggal, cutoff fetched_at, projection allowlist, limit/offset dan timeout 8 detik. Filter satu hari memakai equality agar indeks tanggal/kode dapat dipakai tanpa sort tambahan. JSON conversion seluruh row untuk open_price diganti pembacaan kolom langsung; format respons uang tetap string.
- bei_eod_repository dan repository.recent_bei_eod_closes memakai query bersama. Aggregate Screener, Market Intelligence/coverage/breadth dan valuasi list Portofolio membaca view yang sama. Query personal Portofolio tetap dibatasi user_id; route authorization dan kontrak API tidak diubah. Insert/import tetap menulis tabel asal dengan constraint conflict yang sudah ada. Tidak ada snapshot/price table baru.
- Verifikasi actual read-only: view kind v dan 209.184 baris, base tetap 209.184, current tetap945, arsip tetap1890; list100, histori BBCA218, screener50, breadth945, latest signals10 berhasil. Query portofolio owner yang tidak ada mengembalikan0. EXPLAIN single-day page memakai ix_bei_eod_summary_date_symbol, execution 0.131ms pada satu observasi lokal; bukan benchmark/garansi.
- 57 test frontend dan 37 test backend terpilih lulus. Menambah10 kasus query bersama (bind injection-safe, cutoff, batas, projection, consumer/format kompatibel, timeout, equality tanggal). Syntax8file/diffcheck lolos. Tidak menjalankan write/concurrency database integration test karena database test terisolasi belum tersedia; tidak memakai database aplikasi untuk test mutasi. Build frontend tidak diulang karena tidak ada perubahan frontend/dependency di tugas ini.
- PROJECT_CONTEXT.md tetap tidak ditemukan di lokasi acuan/pencarian induk. README, docs/bei-eod-summary.md dan arsitektur diperbarui.

## 2026-11-29 - Lanjutan trailing BEI dan rencana penyederhanaan tabel

- Atas permintaan melanjutkan pekerjaan dan menghapus/menggabungkan tabel tidak terpakai, membaca ulang README, log, architecture, trailing dan backtest docs. PROJECT_CONTEXT tetap tidak tersedia. Mempertahankan seluruh perubahan pengguna yang sudah ada. Pengujian tetap menggunakan izin eksplisit sebelumnya.
- Audit read-only 43 tabel publik: jumlah baris, referensi runtime app/scripts dan constraint kedua arah tersimpan di docs/DB_TABLE_DEPENDENCIES_2026-11-29.json. Hanya xbrl_document dan xbrl_fact yang kosong serta tanpa referensi runtime; parser XBRL bekerja pada file. Tabel lain masih dipakai atau menyimpan data/audit. Tidak menggabungkan ledger/posisi/histori yang memiliki semantik berbeda.
- Backup custom PostgreSQL kedua tabel dibuat di data/backups/unused_xbrl_before_cleanup_20261129T030604Z.dump (8.972 byte), berhasil diperiksa pg_restore --list dan memuat kedua tabel. Draft038 di docs/migration-drafts mengambil lock eksklusif timeout5s, menolak tabel nonempty, drop fact sebelum document tanpa CASCADE, serta downgrade mengembalikan schema/index/constraint asli. Draft sengaja di luar rantai Alembic sampai persetujuan konkret sesuai AGENTS2.13/11. Active revision tetap037, jumlah tabel43. Tidak ada drop, penggabungan fisik atau kehilangan data.
- Trailing BEI kini memakai history_query dari view bersama, pada connection transaksi posisi yang sudah memeriksa ownership dan mengunci akun. Source default BEI (source lama eksplisit tetap kompatibel). Tidak mengubah paper_position.stop_price atau risk_at_stop dan tidak membuat order. UI menghapus input sumber, memilih posisi aktif pertama, memakai label harga tertinggi sejak beli, mencegah double submit dan mengabaikan respons akun lama.
- Memperbaiki fixture 11 kasus batas sinyal: candle memiliki close_price valid dan tanggal berurutan, sumber BEI pembanding dimock agar tidak mengakses DB. Ekspektasi sinyal/batas skor tidak dilonggarkan. Menambah5 test trailing (dua jenis akun, BEI/legacy, ownership-before-read, monotonic stop, default source),2 test frontend (submit tunggal/source dan stale account response),3 test draft migration (nonempty guard/order dan downgrade PostgreSQL DDL).
- Validasi: 59 test frontend lulus;85 test backend terpilih lulus ditambah3 test draft migration lulus; build frontend1835module lulus; shared control browser45control per skenario lulus pada375/768/1366/1920px terang/gelap; git diff --check kedua repo lulus. Ada deprecation warning Starlette/anyio dan cookie test, bukan kegagalan. Read-only histori BBCA20bar menghasilkan ATR14=192.86 dari harga terakhir2026-11-27 tanpa menyimpan trailing pengguna.
- Belum menjalankan transaksi/concurrency integration DB karena konfigurasi test DB dinonaktifkan sebelumnya; test backend menggunakan URL dummy port1 berakhiran_test dan mock, bukan DB aplikasi. Browser di atas memeriksa komponen global, belum seluruh alur login/transaksi/popup interaktif. Tidak mengaktifkan scheduler. Backtest BEI belum diaktifkan karena waktu publikasi sumber tidak tersedia dan waktu impor histori tidak boleh dimundurkan untuk melewati guard point-in-time; perubahan mode/kontrak memerlukan keputusan terpisah. Rencana/detail tersisa di docs/DB_SIMPLIFICATION_PLAN_2026-11-29.md.

## 2026-11-29 - Pagination FDS, total hasil dan formula SQL tersimpan

- Pengguna meminta nomor pagination tidak bertambah satu-satu dan menjadikan FDS acuan. Membaca D:/Office/FDS/fds-jateng/fds-fe-new/src/components/ui/BasePagination.vue. Komponen lokal kini menampilkan rentang/total, pilihan10/25/50/100, window5nomor sesuai algoritma FDS, tombol arah ikon pada mobile. Tetap BaseButton/BaseSelect/token aplikasi; tidak menyalin mekanisme auto-fit/dependency FDS. Mengubah page size mereset offset; tanpa total tidak menebak nomor halaman.
- GET signals menambah opt-in include_total=true dengan meta.total sesudah filter/ranking sebelum pagination; caller lama tetap memiliki kontrak yang sama. Frontend Market Intelligence memakai total terfilter. Actual read-only945sinyal=>95halaman pada10baris; BUY158/HOLD562/SELL121/NO SIGNAL104. Offset940 menghasilkan5baris. Tidak menyimpan count atau menambah snapshot.
- Pengguna kemudian meminta SQL disimpan di tabel agar dapat diubah/test langsung di DB, lalu menetapkan nama formula. Menambah dan menerapkan migration038_formula additive dari037: satu tabel formula, seed market.signals berisi SQL filter/ranking/order yang sebelumnya di Python. Tidak menghapus harga, sinyal, ledger atau tabel lama. Current revision038_formula; jumlah tabel44. Draft penghapusan XBRL yang belum disetujui dipindah nomor039(parent038), tetap di docs/migration-drafts dan di luar chain aktif.
- app/db/formula.py mengeksekusi nama tetap dari backend dengan parameter bound; transaksi READ ONLY sebelum SELECT pertama, timeout8s, pagination terbatas, pemeriksaan parameter dan kolom respons tepat. Formula invalid/disabled/hilang/errorDB menjadi503 tanpa SQL/error sensitif. Tidak ada endpoint SQL/nama bebas dan tidak memindahkan query personal. List/count menggunakan satu definisi dariDB tanpa cachekode/fallbackSQLPython. Scope awal hanya sinyal Market Intelligence, query modul lainnya belum dipindahkan.
- Formula memiliki version,updated_at,updated_by(session_user) dan historyJSONB versi konfigurasi. Trigger UPDATE menyimpan versi sebelumnya; nama/scope immutable dan DELETEditolak. Downgrade menolak konfigurasi yang telah berubah/bertambah hingga diekspor dan direview. Audit actor adalah akunDB, belum aktor aplikasi individual karena belum ada editor UI/API.
- Menambah docs/FORMULA.md, probeSQL docs/sql/test_market_signals_formula.sql (BEGIN/SET READ ONLY,timeout,NOTICE total,ROLLBACK), dan CLI scripts.database.test_formula yang hanya membaca formula tersimpan. Probe aktual read-only menghasilkanNOTICE945; CLI filterBUY total158/returned10. Tidak menguji perubahan SQL/trigger/DML dengan mutasi padaDBaplikasi.
- Validasi frontend60testlulus, build1835modulelulus, browser45kontrol+skenario paginationFDS lulus375/768/1366/1920 terang/gelap tanpa overflowpagination. Backend44testterpilih lulus mencakup formula guards/read-only ordering/binds/count/shareddefinition/errorredaction/scope/resultcontract, APIkompatibilitas/total/filter, sinyal dan draftcleanup; masih ada deprecationwarning anyio. Konfigurasi DBtestterisolasi tetapdinonaktifkan, maka testmutasi/concurrency/audittriggerintegrasi belum dijalankan. Pemeriksaan actualDB terbatas migrasi additiveyangdiminta dan read-only probes. README dan dokumentasi architecture/API/DBplan diperbarui.


## 2026-11-29 - Kelanjutan dokumentasi formula bersama039

- Membaca aturan, README, log, arsitektur, executor, kontrak, migration039 dan consumer. PROJECT_CONTEXT.md tidak ditemukan pada lokasi acuan. Perubahan yang sudah ada dipertahankan.
- Menemukan implementasi039 dan artefak FORMULA_GLOBAL_VALIDATION_2026-11-29.json sudah tersedia, sementara panduan masih menyatakan hanya satu formula. Menyelaraskan FORMULA.md, README dan FRONTEND_ARCHITECTURE dengan sepuluh kontrak runtime, batas hasil, cutoff histori, pemisahan query personal dan langkah penambahan formula.
- Artefak validasi sebelumnya mencatat revision039, 209184 harga dan945 current signal; angka ini tidak diverifikasi ulang pada sesi ini. Tidak menjalankan migration, publikasi, mutasi database, test, build atau lint. Test ditunda karena belum ada persetujuan eksplisit pada percakapan ini. Pemeriksaan diff dokumentasi dilakukan terpisah.
- Tersisa: pengujian integrasi audit trigger/DML/concurrency pada database test terisolasi setelah persetujuan. Draft040 penghapusan XBRL tetap di luar chain aktif dan tidak diterapkan.


## 2026-11-29 - Rapikan tabel BEI dan cleanup database040

- Pengguna mengizinkan penyederhanaan struktur DB dan penghapusan yang diperlukan. Audit ulang read-only pada039:44 tabel, xbrl_fact/document kosong dan tidak dipakai runtime; FK hanya fact ke document. Tidak menggabungkan histori/ledger/identitas atau menghapus tabel kosong yang masih dirujuk layanan.
- Backup baru data/backups/unused_xbrl_before_cleanup_20261129T033942Z.dump (8972byte), pg_restore --list berhasil membaca kedua tabel. Memindahkan draft040 ke migrations/versions, menyesuaikan lokasi fixture test, lalu menerapkan Alembic040. Guard lock5s/empty-check/drop tanpaCASCADE tetap tersedia; downgrade mengembalikan schema.
- Verifikasi read-only pascamigrasi: revision040_remove_unused_xbrl,42 tabel, kedua tabel hilang dan jumlah baris semua tabel lain sama. Bukti docs/DB_CLEANUP_2026-11-29.json; DB_SIMPLIFICATION_PLAN diperbarui. Tidak mengubah ledger atau mempublikasikan sinyal.
- BeiEodSummary.vue memakai market-table-wrap dan baseline Data Saham di style.css; menghapus override ukuran/padding lokal, mempertahankan angka rata kanan/tabular. Menambah scope header, aria-busy, region scroll fokus keyboard dan loading awal agar tidak menampilkan empty saat request berlangsung.
- Test otomatis, browser responsive/tema dan downgrade aktual tidak dijalankan karena belum ada persetujuan pengujian. Build serta pemeriksaan diff dicatat setelah selesai. Tidak menambah dependency atau mengubah kontrak API.
- Hasil validasi akhir: npm.cmd run build berhasil (1835 modul); git diff --check frontend untuk file terkait dan backend berhasil, hanya peringatan konversi LF/CRLF. Test suite dan pemeriksaan browser tidak dijalankan.


## 2026-11-29 - Jarak pagination Data Saham

- Menemukan table-pagination (justify-content:space-between untuk wrapper info/nav) dipasang langsung pada nav tombol Data Saham, sehingga tombol tersebar selebar panel. Mengganti kelas menjadi pagination-navigation yang juga mengelompokkan tombol Market Intelligence dengan gap4px. Tidak mengubah chunk/cache, nomor halaman atau request API.
- Test tidak dijalankan karena belum ada persetujuan eksplisit; perubahan satu kelas layout. Build dan diff diperiksa setelah perubahan. Pemeriksaan visual browser belum dijalankan.


## 2026-11-29 - Pagination global rata kanan

- Sesuai instruksi pengguna, navigation pagination global memakai margin-left:auto dan justify-content:flex-end, termasuk breakpoint mobile. Menyamakan nav standalone Data Saham/favorit/portofolio dan kelompok tombol Berita. Informasi jumlah data tetap terpisah; tidak mengubah pagination API atau state.
- Test dan browser tidak dijalankan karena belum ada persetujuan pengujian. Validasi build dan diff dicatat setelah selesai.


## 2026-11-29 - Standar lima nomor dan struktur pagination FDS

- Membaca ulang BasePagination FDS. Menyamakan struktur info kiri, nav kanan, tombol arah dan kelompok maksimal5nomor dengan window bergeser mengikuti halaman aktif. Jumlah baris per halaman tetap10; angka5 adalah jumlah nomor navigasi.
- Data Saham kini memakai BasePagination bersama Market Intelligence; availablePages menyediakan nomor yang sudah diketahui dari chunk, tanpa mengarang total. Klik nomor chunk tetap melalui loadEodPage/cache yang ada, next tetap mengikuti hasMore. BasePagination mempertahankan include_total caller Market Intelligence dan pilihan page size.
- Test/browser ditunda karena belum ada persetujuan eksplisit. Build dan diff diperiksa setelah perubahan.
- Validasi akhir: npm.cmd run build berhasil (1835 modul), git diff --check file frontend terkait berhasil. Test otomatis dan browser tidak dijalankan.


## 2026-11-29 - Konsolidasi penyimpanan sinyal dan kerapian formula041

- Pengguna mengizinkan penggabungan data ke tabel yang ada untuk menyederhanakan struktur. Memilih satu domain sinyal yang kolomnya identik dan tidak memiliki incoming FK. Rencana041 ditulis sebelum penerapan; table personal/ledger/RBAC tidak digabung karena semantik dan ownership berbeda.
- Backup seluruh DB format custom dibuat di data/backups/before_signal_merge_20261129T034813Z.dump (6135963byte), katalog pg_restore --list terbaca. Menambah ignore khusus data/backups agar backup privat tidak ikut commit.
- Migration041 menambah is_current pada market_signal, memindahkan945current tanpa menghapus1890arsip, membuat unique index parsial per jenis, memeriksa count/content, memperbarui dua formula via trigger audit lalu drop market_signal_current tanpaCASCADE. Guard advisory publication/lock5s dan penolakan SQL custom tersedia. Downgrade memisahkan schema/current kembali dan mengembalikan formula; belum dijalankan.
- Publisher memilih conflict index sesuai current/arsip pada satu tabel; status dan guard harian membaca is_current. Kontrak respons API/permission/cutoff/once-daily tetap. Tidak menjalankan publikasi atau provider.
- Verifikasi operasi read-only setelah penerapan: revision041_unified_market_signal,41tabel,2835sinyal (1890arsip/945current). Fingerprint SHA256 seluruh kolom bisnis+is_current sama sebelum/sesudah; semua count tabel lain tetap. Dua formula terkait versi2, delapan lainnya tetapversi1. Bukti docs/DB_SIGNAL_MERGE_2026-11-29.json.
- Merapikan README, FORMULA, DB_SIMPLIFICATION_PLAN dan menambah DATABASE_STRUCTURE sebagai acuan schema terkini. Menambah regression tests formula contracts/guards/audited updates tetapi TIDAK menjalankannya karena belum ada izin pengujian. Syntax AST dan diff diperiksa; tidak menjalankan test/build/lint/browser atau downgrade aktual. Pengujian write/upsert/concurrency/downgrade terisolasi masih tersisa.


## 2026-11-29 - Pengujian konsolidasi041 disetujui

- Pengguna memberi izin eksplisit pengujian. Test unit backend dijalankan dengan APP_ENV=test dan URL dummy port1 berakhiran_test agar koneksi tak disengaja tidak mencapai DB aplikasi:50lulus (unified/formula/publication/source/analysis-date/BEI-query/cleanup040). Satu warning deprecation anyio/Starlette.
- Menambah tests/test_signal_merge_integration.py dan runner scripts/database/run_signal_merge_tests.py. Runner membuat database acak codex_signal_*_test, restore schema-only dari backup pra041, seed10formula serta3sinyal sintetis tanpa data pengguna, dan selalu drop database buatan sendiri di finally. Tidak mengubah .env atau DB aplikasi.
- Integrasi PostgreSQL final:1test lulus mencakup upgrade041, pemisahan downgrade040 dan upgrade ulang dengan isi sama, formula current/arsip/count/coverage, audit version/history, dua upsert paralel tanpa duplikasi/current growth, archive conflict update, penolakan DML readonly, lock publikasi menolak migrasi, serta downgrade menolak SQL custom tanpa merusak schema/data. Runner final exit0 dan database test terhapus. Downgrade hanya dijalankan pada DB sementara, bukan DB aplikasi.
- Frontend node --test tests/*.test.js:60lulus. README/prosedur pengujian dan laporan041 diperbarui. Diff check dijalankan. Tidak ada pengujian browser baru, provider fetch atau publikasi sinyal aplikasi.


## 2026-11-29 - Aktivasi RSS Berita CNBC/CNN

- Membaca implementasi/runtime/doc berita. RSS CNBC/CNN dan ANTARA tersedia; ketentuan CNBC/CNN403, ANTARA membatasi pribadi/nonkomersial. Pengguna kemudian menyatakan sudah memiliki izin dan menginstruksikan pengambilan CNBC/CNN; konfirmasi dicatat di config/news_sources.json/katalog. ANTARA tidak diaktifkan. GDELT terms terbuka dengan atribusi, namun percobaan live gagal dan pemeriksaan berikutnyaHTTP429; tidak melakukan retry agresif/bypass.
- Sinkronisasi backend yang sudah ada menyimpan100CNBC+100CNN, headline/link/provenance/timestamp saja. Ulang melalui worker --once --skip-gdelt:0baru/200valid. Repository list_articles(20,0) menghasilkan20baris; tidak ada timestamp null. Tidak menambah tabel/migration/dependency atau menyentuh sinyal/ledger.
- Worker membaca daftar feed konfigurasi, RSS didahulukan dan gagal provider tidak menghentikan sumber lain; menambah --once/--skip-gdelt. HTTP429 GDELT punya pesan khusus. UI menyatakan sumber utama/pelengkap, atribusi GDELT serta ringkasan status lintas provider dan last-success terbaru; gagal GDELT tidak menutupi RSS sukses.
-11test backend unit berita/worker lulus;1test integrasi permission database lama sengaja deselected agar tidak menyentuh DB aplikasi.62test frontend lulus. Build/diff diperiksa setelah implementasi. Belum verifikasi browser login; tidak mendaftarkan scheduler atau menyalakan worker background. Bukti docs/NEWS_INGESTION_2026-11-29.json.
- Validasi akhir build frontend berhasil (1836 modul); diff check file terkait berhasil.62test frontend dan11unit backend lulus sebagaimana hasil proses aktual.


## 2026-11-29 - Tombol ambil berita dan penyederhanaan header

- Pengguna meminta pengambilan berita saat klik. Menambah POST /api/v1/news/sync: Origin/news.view/role.manage di backend; sumber tetap dari config, bukan URL request. Claim atomik news.manual pada provider_sync membatasi5menit global tanpa tabel/migration baru. Sukses parsial tetap menyimpan data, semua gagal503, cooldown429; error provider sensitif tidak dibocorkan. Actor ID dicatat logger tanpa token.
- Memindahkan implementasi RSS dan pembacaan sumber ke app/modules/news/rss.py/sources.py agar API tidak bergantung CLI. scripts/news/sync_rss.py menjadi wrapper kompatibel dan worker memakai modul runtime bersama.
- Frontend services/news.js menyediakan POST eksplisit; tombol pengelola mencegah submit ganda, menampilkan busy/error/summary, reset filter dan reload offset0 setelah sukses. GET memakai apiCache:false untuk membaca hasil baru. Perbarui tetap hanya reload cache backend, tanpa provider.
- Atas koreksi pengguna, menghapus hanya paragraf sumber dan badge status mentah; kartu jumlah artikel/publisher/bahasa/status ringkasan dikembalikan. Atribusi GDELT di footer hanya bila halaman memuat data GDELT.
- Backend unit berita/worker/ingestion16lulus,1test DB lama deselected untuk menghindari DB aplikasi.65test frontend lulus sebelum koreksi kartu, lalu5test news terkait diulang dan lulus setelah koreksi. Build/diff akhir diperiksa. Belum menjalankan klik browser login atau test request provider melalui endpoint baru; pengambilan RSS nyata sudah diperiksa melalui CLI pada tahap sebelumnya. Tidak menyalakan scheduler/background worker.


## 2026-11-29 - Filter relevansi berita pasar042

- Pengguna menemukan promo TV/kulkas Transmart di menu Berita. Menambah policy judul versi1 di config/news_relevance.json, helper relevance.py untuk allowlist pasar/keuangan/makro dan veto kombinasi promo+retail. Batas token; nama retailer saja tidak diblokir. Filter heuristik, bukan ML/confidence atau pembaca isi artikel.
- RSS.store dan repository.store_articles GDELT memfilter sebelum INSERT. list_articles dan load_market_news_contexts kini memakai named formula news.articles/news.market-context dariDB; filter diSQL sebelumLIMIT/OFFSET, kontrak kolom tetap dan cutoff konteks dipertahankan. Migration042 additive diterapkan;41tabel tetap, formula10menjadi12. Tidak menghapus berita lama atau mengubah sinyal/ledger.
- Verifikasi read-only200judul tersimpan:66relevan/134ditolak, semua7promo Transmart ditolak; hasilPython danPostgreSQL identik. list_articles(20,0) menghasilkan20judul relevan. Bukti docs/NEWS_RELEVANCE_2026-11-29.json. Perubahan kebijakan juga berlaku pada arsip melalui query saat dibaca.
-55test backend unit terkait lulus (relevance/promo false positives, RSS/GDELT storage, cutoff, formula contract, ingestion/source isolation);1test permissionDB lama deselected, tidak menjalankan testmutasi padaDBaplikasi. Satu warning deprecation anyio/Starlette. Diff diperiksa. Frontend/build/browser tidak diulang karena tidak ada perubahanfrontend/dependency. Judul ambigu tanpa keyword dapat terlewat; policy dapat disesuaikan beserta regressiontest.


## 2026-11-29 - Nama emiten berita dan lebar Publisher

- Atas contoh Bank Mandiri dari pengguna, tag_issuers mengenali nama master tanpa awalanPT/akhiranPersero/Tbk. Bank Mandiri(Persero)Tbk. menjadi Bank Mandiri ->BMRI; tidak menebak Mandiri/BRI/BCA sebagai alias. Pencocokan berbasis batas token dan master aktif; payload tag tetap sama, tagging_method diperbarui issuer_master_legal_name_v2. Berlaku pada pembacaan berita lama tanpa menulis ulang artikel. Filter relevansi pasar sebelumnya tetap berlaku.
-36test backend news/relevance lulus,1test DB lama deselected; mencakup nama pendek/legal/case/multi-emiten dan contoh ambigu MandiriUtamaFinance/BankSyariahMandiri/substrings. Tidak melakukan mapping berdasarkan nama bebas atau memanggil provider.
- Pengguna meminta Publisher diperlebar. Mengganti grid desktop7kolom sempit menjadi4kolom dengan Publisher minimum240px; breakpoint3/2/1kolom tetap. Menghapus deklarasi grid lama yang redundan. Style memakai stylesheet bersama dan kontrol/token global; tidak membuat komponen baru. Build/diff diperiksa setelah perubahan; browser belum diverifikasi.


## 2026-11-29 - Koreksi lebar dropdown Publisher

- Sesuai koreksi pengguna, mengembalikan grid filter Berita sebelumnya. Hanya popup Publisher diberi minimum260px lewat prop opsional menuMinWidth pada BaseSelect. Trigger/form tidak diperlebar; popup tetap diclamp ke visual viewport dengan margin8px. Select lain memakai default0 sehingga lebar lama tetap. Build/diff diperiksa; browser belum diverifikasi.


## 2026-11-29 - Lebar popup select mengikuti teks secara global

- Atas instruksi pengguna, BaseSelect mengukur lebar intrinsik menu max-content setelah dirender, termasuk font aktual/padding/checkmark. Popup minimal selebar trigger dan maksimal visual viewport dengan margin8px; long label wrap setelah mencapai batas layar. Posisi dan tinggi flip dihitung ulang setelah lebar akhir agar tetap terlihat. Berlaku juga saat opsi/search berubah.
- Menghapus menuMinWidth dan override260px Publisher karena sudah digantikan perilaku global. Ukuran trigger/grid form tetap. Build/test frontend dan diff diperiksa setelah perubahan; pemeriksaan browser khusus sizing belum dilakukan.


## 2026-11-29 - Hindari kata Naik menjadi ticker NAIK

- Laporan pengguna: judul asli artikel61 HargaMinyakNaikLagi mendapat tagNAIK. Penyebab ticker dibandingkan ke token casefold. Mempertahankan case ticker dan batas token; nama emiten tetap dinormalisasi tanpa suffix hukum.
- Ticker ambigu (kata sentimen dan kata umum sepertiNAIK/AMAN/SINI/CASH/DATA/BANK) memerlukan penanda eksplisit (NAIK), IDX:NAIK, $NAIK atau saham/emiten NAIK. Judul seluruhnya kapital hanya memakai marker terstruktur/nama emiten, bukan kata uppercase biasa. method issuer_master_explicit_ticker_v3. Tidak mengubah sentiment lexicon atau membuat hubungan harga minyak->sahamNAIK.
-50test unit news/relevance lulus,1testDB permission deselected.14kasus baru meliputi judul asli, variasi kapital, penanda ticker, nama perusahaan, kata umum dan tickernormal. Verifikasi read-only artikel61 terhadap semua master emiten aktif:issuer_tags kosong. Tidak mengubah/menghapus artikel; tagging ulang saat dibaca. Diff diperiksa; frontend/build/browser tidak diulang karena backend saja.


## 2026-11-29 - Hasil ambil berita memakai notifikasi global

- Sesuai permintaan pengguna, menghapus paragraf busy/sukses/error sinkronisasi di bawah header yang menambah jarak vertikal. Busy tetap pada tombol; hasil memakai notify global:success hijau (termasuk0berita baru),warning untuk sukses parsial/cooldown409/429,error untuk kegagalan lain. Tidak menambah komponen/warna lokal atau mengubah API. POST sudah menonaktifkan notifikasi otomatis sehingga tidak ada toastganda.
- Menyesuaikan regressiontest notifikasi sukses0insert/parsial/cooldown/gagal dan submitganda/reload. Test frontend, build dan diff diperiksa setelah perubahan. Browser belum diverifikasi.


## 2026-11-29 - Hapus keterangan sumber di Market Intelligence

- Sesuai instruksi pengguna, menghapus paragraf sumber BEI/perbedaan tanggal/perilaku Perbarui di bawah header. Tidak mengubah tanggal, sumber data, API atau kalkulasi. Diff diperiksa; test/build tidak diulang untuk penghapusan satu paragraf statis.


## 2026-11-29 - Banner hasil proses di bawah judul dan jarak tab

- Pengguna meminta banner panjang setelah eyebrow/h1/deskripsi pada setiap menu. GlobalNotification kini normal-flow/full-width, bukan toastabsolute320px. Komponen yang sama ditempatkan setelah header18halaman dan dihapus dariAppLayout agar tidak ganda. Pesan panjang wrap tanpa line-clamp; ikon/tombol tutup, tone sukses/error/warning/info berbasis token, aria role, timer serta pause hover/focus tetap. Saat kosong tidak ada slot yang memakan ruang.
- DataSaham: kedua tab memakai grid2kolom sama lebar. Sesuai koreksi terakhir pengguna, padding dan ukuranstandar tombol dipertahankan; yang dirapatkan jarak eksternal layout (gap14menjadi8px), bukan padding tab. Tidak mengubah tab/state/cache atau alur API.
-68testfrontend lulus setelah penempatanbanner. Buildakhir1836modul dan diffcheck lulus. BrowserEdge memakai komponenSSR asli/CSSbuild:45kontrol, pagination,4banner(sukses/error/warning/info) dan2tab sama ukuran/paddingsemula lulus pada375/768/1366/1920px light/dark. Pemeriksaan banner mencakup fullwidth konten dengan memperhitungkan gutter scrollbar, urutan setelahheader/sebelumkonten, role, normalflow dan tanpa overflow. Ini fixturekomponen, bukan alur halaman/login/API end-to-end.


## 2026-11-29 - Samakan jarak tab ke panel dan label Riwayat harga

- Pengguna mengklarifikasi jarak tab ke panel, bukan jarak baris tabel. Browser fixture menemukan EOD28px vs Riwayat14px: margin14px .stocks-page .panel menambah gap global14px padaEOD, sedangkan panelRiwayat margin0. Menambahkan margin0 khusus stocks-table-panel di dalam stocks-tab-content dan membuang utility margin20px lama yang redundan. Paddingtab/panel/baris tabel tidak diubah.
- Jarak akhir14px sama untuk kedua tab. Catatan gap8px tugas sebelumnya bukan ukuran efektif karena aturan .app-content .market-data-page menetapkan gap14px; koreksi ini mengikuti ukuran Riwayat aktual.
- Atas permintaan berikutnya, menambah eyebrow DATA HISTORIS di atas Riwayat harga, memakai class/token hijau(teal) yang sama dengan headingBEIEOD. Tidak mengubah query/state/API.
- BrowserEdge fixture CSSbuild lulus8kombinasi375/768/1366/1920px light/dark untuk jarak kedua tab14px, selain kontrol/banner/pagination sebelumnya. Build dan diff diperiksa. Penambahan label statis tidak memerlukan testlogika baru; belum memeriksa alur halaman dengan login/data nyata.


## 2026-11-29 - Konsistensi padding dan jarak heading Data Saham

- Pengguna melihat perbedaan padding/jarak judul antartab. PanelEOD sebelumnya efektif16px, Riwayat14px; class p22/p14 dan radius14/radius8 bertumpuk. Menyamakan panel dalam stocks-tab-content ke margin0/padding14px/radius8px dan membersihkan utility panelEOD/formRiwayat yang bertentangan.
- Heading memakai jarak4px antara eyebrow/judul/deskripsi dan margin12px ke form. Menghapus margin18/mb0important yang berbeda; aturan h2/p lebih spesifik agar margin lama tidak menimpa. Struktur aksi/tanggal dan isi tetap, paddingtab/baristabel tidak berubah.
- Build1836modul/diff lulus. BrowserEdge8kombinasi375/768/1366/1920px light/dark lulus: padding kedua panel14px, gapeyebrow->judul4px, heading->form12px dan tab->panel14px sama, selain fixturekontrol/banner/pagination sebelumnya. Fixturekomponen/CSSbuild, bukan akun/halamanE2E.


## 2026-11-29 - Tanggal Kalender Ekonomi memakai komponen global

- Mengganti dua BaseInput type=date (Dari/Sampai) di Calendar.vue dengan MarketDatePicker yang sudah dipakai menu lain. Label aksesibel dan disabled saatloading eksplisit; tidak membatasi ke tanggalimpor BEI karena kalender ekonomi memiliki jadwal tersendiri. v-modelYYYY-MM-DD, konversiWIB dan inclusive-end di services/calendar.js tetap. Tidak membuat datepicker/style/dependency baru. Build/diff diperiksa; alur browser Kalender khusus belum diverifikasi.


## 2026-11-29 - Rencana kalender resmi otomatis043

- Pengguna meminta pengambilan jadwal tanpa CSVmanual. Memeriksa kalenderpublikBI/BPS dan robots. BI page/resmi200 dan robotsAllow/ (path/Lists dan_layouts dilarang, tidak diakses); parser memakai tabelpublik RDG No/Bulan/Waktu,24hari dari12rentang bulan2026. BPS page200 client-rendered tanpa jadwal tabel diHTML; integrasiBPS tetapdisabled sampai kontrakstabil/akses diverifikasi, bukan menebak endpointinternal.
- Rencana043: satu kolom scheduled_date opsional pada calendar_event yang sudahada, scheduled_at nullable dengan checkminimal salahsatu tersedia dan unique/indexparsial date-only. DataCSVlamaberjam tetapkompatibel dan importerlamatetapjalan. ResponsAPI menambah scheduled_date/time_precision/importance_basis; scheduled_at dapatnull untukperistiwabaru date-only, frontendditangani bersama. Jam tidakdiisi00:00palsu. Downgrade menolak saatdate-only masihada untukmencegahkehilangandata.
- calendar.events disimpan pada tabel formula; parameterstart/end bound, date-only pakairentangtanggalWIB dan datetime tetappakairentangtimestamp. Formula/error/read-onlyexecutor tetap. Tidakmenambah tabel/dependency/providerberbayar.
- AdapterBI dibatasitimeout/ukuran4MB, formatberubah/jadwaltidaklengkap ditolak sebelumwrite. Konfigurasienable/source/importance/cooldown; importancehigh adalahpolicyaplikasi, bukanlabeldariBI. POSTsync membutuhkanOrigin, market.view danrole.manage; claimglobalprovider_sync satupengambilan/jam. Upsertdate-only berdasarURL+judulbulanan/hari agarperubahantanggal tidakmembuatduplikat. Sumbergagal mempertahankanhasillama. Tidakmengaktifkanscheduler.
- BackupDB dilakukansebelummigrasi/pengisian. Testunit28lulus sebelumimplementasidatabase; pengujianintegrasiterisolasi danverifikasihasil dicatatsetelahnya.

- Penerapan043 selesai setelah backup penuh data/backups/before_calendar_auto_20261129T044823Z.dump(6148035byte), katalogbackupterbaca. Pengambilan nyataBI menyimpan24date-onlyRDG2026; querydefault90hari menghasilkan15/16Desember2026. Database tetap41tabel,formula13definisi. Bukti docs/CALENDAR_AUTOMATIC_2026-11-29.json; tidak memalsukanjam.
-28testunitbackend lulus; integrasiPostgreSQLdisposable1test lulus untukmigrasi,upsert0duplikat,cooldown,revision/range/date-only+datetime,downgradeguard dan roundtrip. Runner schema-only diperluas dengan--suitecalendar; database temporerterhapus.71testfrontend lulus danbuild1836modul berhasil. Satu warningdeprecation anyio. Tidak menjalankan testmutasi/downgrade diDBaplikasi; pengisiannyata melalui serviceCLIoperator sesuai permintaanpengguna.
- README/FORMULA/DATABASE_STRUCTURE dan panduan CALENDAR_AUTOMATIC diperbarui. Klikbrowserlogin belum diperiksa; BPSbelumterhubung dan schedulerbackground tidakdiaktifkan. Fileprobesementara dihapus; tidak menyimpan credential/HTMLsumber di repository.


## 2026-11-29 - Kalender mengikuti tabel global

- Sesuai arahan pengguna, Calendar.vue tetap memakai baseline market-table-wrap/tableglobal tanpa style baru. Merapikan template, scopeheader dan regionscroll yang fokuskeyboard. Nama sumber bi.calendar.rdg ditampilkan Bank Indonesia; separator jadwal tanpa jam diperbaiki dan nilai tanggal/kepentingan kosong punya fallback.
- Mengganti tombolpagination lokal dengan BasePagination global,20baris/halaman dan hasMoreberdasar panjangresponse tanpa totalpalsu. Header/filter/API/pengambilan tetap. Testcalendarfrontend,build dan diff diperiksa setelahperubahan; pemeriksaanbrowser khusushalamanKalender belum dilakukan.


## 2026-11-29 - Spacing, pagination dan perataan jadwal Kalender

- Pengguna menilai filter terlalu dekat dan meminta standarDataSaham. Calendar memakai panel14px/radius8 serta pengelompokan headinggap4px. Marginform16pxatas/8pxbawah kini aturanbersama market-table-filters dan stocks-search; tabel tetapglobalpadding6px12px/font/lineheight yang sama. Tidak mengubah pad/barisDataSaham atau layouttab.
- Memperbaiki paginationKalender agar punya totalterfilter: GETcalendar menambah include_total opt-in, meta.total dihitung dari formula calendar.events yang sama. Caller lama tanpaoptin tetap kompatibel. Frontend meminta total, mendukung10/20/25/50/100(default20), nomorhalamanmaks5mengikutiglobal, next/previous serta resetoffsetsaat sizechange. Perpindahanhalaman/size mempertahankan filteryang sudahditerapkan, bukan draftbelumdisubmit.
- Pengguna meminta tanda pemisah JadwalWIB sejajar meski panjangbulanberbeda. Tanggalbulanpanjang, separator dan jam dipisah inline-grid; kolomtanggal18ch tetap, gap8px. Jam tidakdiada-adakan untukdate-only. scheduleParts dipakai render, helper schedule tetaptersedia untukkonsistensiformat/test.
-6testfrontend Kalender lulus;30testbackend calendar/formula lulus denganURLtestdummy. Verifikasiread-only data2026: total24, halaman0=20 danoffset20=4, tanpaIDberirisan. Tidak melakukanmutasiDB/testAPIberakun.
- Build1836modul/diff lulus. BrowserEdgefixture8kombinasi375/768/1366/1920 light/dark lulus: panel14px,margintanggal16/8,sel6/12,font/lineheight samaDataSaham serta posisi separatorJuni/Agustus sama. Fixtureawal diperbaiki agar hierarkiCalendar sesuaihalamanasli(tanpawrappertambahan); bukanalurakunend-to-end.


## 2026-11-29 - Ringkas keterangan filter Kalender

- Mengganti paragraf panjang tentang default/WIB/policykepentingan dengan keterangan ringkas default90hari dan arahan memilih rentangtanggal. Perubahan teks saja; tidak mengubah filter, sumber, tanggal atau query. Diff diperiksa; test/build tidak diulang.


## 2026-11-29 - Default tabel Kalender10baris

- Mengubah pageSizeawalCalendar dan defaultargservicescalendar menjadi10sesuai permintaanpengguna; pilihan20/25/50/100 tetap tersedia. Tidak mengubah defaultbackend untukcallerlama; frontend mengirimlimit10 eksplisit. Regressionpagination disesuaikan10->halamanberikutnya->ganti20/resetoffset. Testterkait/build/diff diperiksa.


## 2026-11-29 - Animasi notifikasi dan modal SweetAlert2

- Pengguna meminta animasimasuk/keluar notifikasi/modal, lalu mengarahkan agar dialogbrowser dihapus dan memakaiSweetAlert2. GlobalNotification memakai Transitionfade-slide(180msmasuk/140mskeluar) dengan appear/out-in; panelhasilimpor memakai transitionbersama. Banner tetapfullwidth di bawahheading, bukanfloatbaru.
- Semua wrapperSweetAlertglobal memakai showClass/hideClass bersama untuk fade/translate/scale kecil serta backdropfade. Reducedmotion menonaktifkan transition/animation diCSS. Tidak menambah dependency/warna lokal atau mengubahtimer/pause/tutupnotifikasi.
- StockEodDetail dipindahkan dariHTMLdialog/showModal keSweetAlert2 via helper showContentDialog/closeContentDialog. Data direnderVue melaluiTeleport keHTMLElement, bukan interpolasiHTMLmentah. Eventclose dikirim setelahdidDestroy sehingga isi tidak hilang sebelum animasikeluar selesai. Cleanupdeactivate/unmount hanya menutup dialog yang memuat kontenkomponen tersebut; tidak menutup popup lain. Labelaksesibel tetapmengacu juduldetail. Helper/nativeCSSsementara yang tidakdipakai dihapus; tidak adaHTMLdialog lagi disrc.
-74testfrontend lulus; build1836modul dan diffcheck lulus. BrowserEdge dengan fixtureinteraktif komponenVue asli memverifikasi notifikasienter/leave serta modalSweetAlertdetail/konfirmasienter/leave pada light/dark, menahanpopup selamaexit dan melepassetelahnya,0dialognative. Reducedmotion diuji menutupmodal tanpa animasi. Fixture memakai datatest dan tanpa akun/backend/provider; bukan alurhalamanberakunend-to-end.

## 2026-11-29 - Perapian Sumber Data serta Pengguna dan Role

- Sumber Data memakai tabel sumber harga historis dan form sumber fundamental yang sejajar. Pengguna dan Role memakai tabel akun/status/role/aksi, pilihan role per baris, editor permission dengan jumlah permission dan tombol simpan terpisah dari grid. Review klasifikasi tetap tersedia dengan tombol Setujui/Tolak.
- Kedua halaman mengikuti panel dan heading bersama, token tema, scroll internal tabel serta layout form yang dapat membungkus. Pagination pengguna dan review memakai BasePagination 20 baris tanpa total buatan. CSS admin lama yang tidak dipakai dibersihkan; tidak menambah dependency atau mengubah API/authorization/data pengguna.
- Build frontend berhasil (1836 modul); git diff --check lulus. Test otomatis tidak dijalankan karena belum ada persetujuan eksplisit untuk tugas ini. Pemeriksaan browser, responsif dan light/dark belum dilakukan. PROJECT_CONTEXT.md tidak ditemukan di lokasi acuan; memakai FRONTEND_ARCHITECTURE.md, README dan development log terbaru.

## 2026-11-29 - Satu role per akun

- Pengguna mengoreksi aturan akun: tepat satu role dengan banyak permission di dalam role. Users.vue memakai BaseSelect tunggal; payload tetap roles:[code] dengan validasi Pydantic dan repository tepat satu elemen. Bootstrap mengganti role sebelumnya secara atomik dan audit before/after; perlindungan Super Admin aktif terakhir tetap.
- Menyiapkan dan menerapkan migration044_single_user_role: unique user_id pada cfg_user_role, validasi duplikasi di bawah lock; tidak menghapus role otomatis. API/create_user memastikan assignment tidak kosong. Downgrade melepas constraint saja.
- Atas instruksi eksplisit pengguna, akun harukaozora@gmail.com diubah dari admin/analyst/super_admin/user menjadi super_admin saja. Backup assignment: data/backups/role_assignment_before_20261129T070221Z.json; perubahan dicatat role_audit dengan basis explicit_user_request_local_operator. Tidak mengubah permission role atau akun lain.
- Verifikasi read-only: revision044, constraintunik ada, akun multirole0, target tepat super_admin dengan26permission pada role. Build frontend1836modul berhasil dan diffcheck kedua repo lulus. Regressiontest admin diperbarui untuk menolak kosong/multirole, assignment/idempotensi satu role dan bootstrap tunggal; tidak dijalankan karena belum ada persetujuan test untuk tugas ini. Browser/responsif belum diperiksa. README, DATABASE_STRUCTURE dan FRONTEND_ARCHITECTURE diperbarui.

## 2026-11-29 - Frontend penugasan satu role

- Users.vue menyatukan kolom role saat ini/penugasan menjadi Role dengan BaseSelect tunggal dan Simpan sejajar; tanpa opsi kosong yang dapat disimpan. Role readonly tampil dengan nama manusia. Simpan nonaktif jika pilihan belum berubah; pengiriman dikunci sejak konfirmasi untuk mencegah submit ganda.
- Menambah Perbarui yang membatalkan cache admin sebelum memuat daftar; profil diambil melalui session store agar sidebar mengikuti permission terbaru. Setelah perubahan role sendiri profil diperbarui sebelum navigasi. Permission tetap dapat dipilih banyak pada editor role.
- File frontend berubah untuk tugas ini: src/pages/Users.vue dan src/assets/styles/style.css. Build1836modul dan git diff --check berhasil. Test otomatis ditunda karena belum diizinkan; browser/light-dark/responsif belum diperiksa. Tidak ada perubahan backend atau data akun pada tugas frontend ini.

## 2026-11-29 - Avatar inisial pengguna pada navbar

- Sesuai klarifikasi pengguna, navbar menampilkan avatar huruf awal akun (haruka menjadi H), dengan menghapus teks email dan chevron pada trigger AccountMenu. Dropdown identitas/role, Keamanan Akun dan Keluar tetap dapat dibuka melalui avatar.
- Menggunakan avatar/token yang sudah ada; trigger44px persegi dengan label aksesibel Menu akun. File: src/components/layout/AccountMenu.vue dan src/assets/styles/style.css. Build1836modul dan diffcheck berhasil; test otomatis ditunda sesuai aturan persetujuan, pemeriksaan browser/responsif belum dilakukan.

## 2026-11-29 - Review IDX-IC dipindahkan ke Fundamental

- Menghapus panel/state/request/review klasifikasi sektor dari Users.vue. Halaman Pengguna dan Role kini menangani akun, role dan permission saja.
- Memindahkan panel yang sama ke components/fundamental/IssuerClassificationReview.vue dan memasangnya di bagian bawah Fundamental hanya untuk permission issuer.classification.manage. Mempertahankan service/API, pagination20, catatan minimal5karakter, konfirmasi dan aksi review. Loading/denied/error/retry terpisah agar tidak mengganggu data fundamental; URL sumber dibatasi HTTP(S). Busy dimulai sebelum konfirmasi untuk menahan submitganda.
- pageCache Fundamental ditambah dependensi issuer-classifications agar refresh dan cache mengikuti lokasi baru. Tidak ada perubahan backend, database, dependency atau permission.
- Build1837modul berhasil; separator teks konfirmasi kemudian dikoreksi menjadi tanda minus ASCII tanpa perubahan logika. Diffcheck lulus. Test otomatis ditunda karena belum mendapat persetujuan; browser/responsif belum diperiksa.

## 2026-11-29 - Kolom Aksi pengguna rata kanan

- Mengganti judul kolom Aksi akun menjadi Aksi di Users.vue dan meratakan header serta sel tombol status akun ke kanan dengan utility text-right. Tidak mengubah perilaku tombol atau permission.
- git diff --check lulus. Test tidak dijalankan sesuai aturan persetujuan; build dan pemeriksaan browser tidak diulang untuk perubahan teks dan perataan ini.

## 2026-11-29 - Urutan role berdasarkan tingkat

- Users.vue mengurutkan tampilan role Super Admin, Admin, Analyst, User; role tambahan ditempatkan setelahnya menurut nama. Berlaku pada daftar Permission per Role dan opsi dropdown penugasan. Urutan hanya untuk tampilan, tidak menambah pewarisan permission atau mengubah hak akses.
- git diff --check lulus. Test otomatis ditunda sesuai aturan persetujuan; build dan pemeriksaan browser tidak diulang untuk perubahan pengurutan ini.

## 2026-11-29 - Kontrol penugasan role di kolom Aksi

- Memindahkan dropdown role dan tombol Simpan pada Users.vue ke kolom Aksi, bersama tombol status akun dan rata kanan. Kolom Role hanya menampilkan nama role aktif. Aksi tampil untuk role.manage atau user.update; kontrol tetap mengikuti permission masing-masing.
- Build frontend1837modul dan git diff --check berhasil. Test otomatis ditunda sesuai aturan persetujuan; browser/responsif belum diperiksa. Dokumentasi arsitektur diperbarui.

## 2026-11-29 - Audit Trail untuk aktivitas API

- Sesuai instruksi pengguna, Audit Akses diganti menjadi Audit Trail pada sidebar/router/halaman. Audit.vue memakai heading/panel/tabel/pagination global, pencarian pengguna/tindakan/target, kategori dan hasil, 10baris awal, total terfilter, waktuWIB dan rincianJSON collapsible. admin.auditPage meminta respons/meta serta bypass cache; kunjungan ulang dan Perbarui memuat audit terbaru.
- Middleware ActivityAuditMiddleware mencatat semua request HTTP API: GET/HEADdata, CRUD, impor/sync/proses, auth dan kegagalan/penolakan dengan aktor terverifikasi, kategori/metode/templateendpoint/kodeHTTP/hasil/durasi dan IDnumerik terpilih. Login menggunakan identitas service tervalidasi; logout mengambil identitas sebelum pencabutan. Anonim dicatat actorNULL. Tidak menyimpan password/token/cookie/body/query/rawpath/response.
- Memakai role_audit yang ada tanpa migrasi/penghapusan. Audit bisnis role before/after tetap; request_activity merupakan catatanakses tambahan. Membaca audit/probehealth/OPTIONS dikecualikan untuk mencegah selflog. DBwriteauditgagal dicatat ke logger tanpa membocorkan driverparams atau mengubah hasil operasi yang terlanjur commit. WebSocket/CLI/background/directSQL dan pembacaan dari cache tidak dicakup, aktivitas lampau tidak direkonstruksi; detail di docs/AUDIT_TRAIL.md.
- Endpoint audit mempertahankan kontraklama dan permission system.audit, menambah category/outcome/search/include_total opsional. ParameterSQLterikat/dicasttext; wildcard pencarian diperlakukan literal. Verifikasi DB read-only revision044/kolomrole_audit cocok, list/countdefault berhasil(total30 saat diperiksa), filterread/success/market serta pencarianpersen/underscore/backslash berhasil. Tidak menulis dataverifikasi.
- Build frontend1837modul berhasil; node--checkadminservice, py_compilebackend dan gitdiffcheckkedua repo lulus; importapp/middlewareregistrasi satu kali diperiksa. Sembilan regressiontestbackend disiapkan, belum dijalankan karena belum ada persetujuan pengujian; pemeriksaanbrowser/responsif belum dilakukan. README, DATABASE_STRUCTURE, FRONTEND_ARCHITECTURE dan AUDIT_TRAIL diperbarui. Tidak menambah dependency.

## 2026-11-29 - Filter metode Audit Trail ringkas

- Mengganti filterkategori/hasil/pencarian frontend dengan dropdown metode GET/POST/PUT/UPDATE/DELETE dan Semua metode. UPDATE memfilter PATCH/UPDATE; metode asli tetap dicatat. Backend menambah method opsional untuk list/count, parameterbound/cast tetap; caller lama kompatibel. Service mengirim method. Regressionvalidasimetode ditambahkan, belum dijalankan sesuai aturanpersetujuan.
- Menanggapi koreksi lebar, melepas form-grid yang membuat label flex:1; dropdownMetode kini180px/maksimallebartersedia, tombolTampilkan tetap di samping saat muat. Tidak mengubah ukuran kontrolglobal.
- Build1837modul berhasil sebelum penyesuaian lebar; py_compilebackend dan verifikasiqueryDBread-only list/count untuk Semua/GET/POST/PUT/UPDATE/DELETE berhasil. Diffcheck lulus. Build tidak diulang untuk penyesuaianlayout kecil; browser/responsif belum diperiksa. docs/AUDIT_TRAIL.md diperbarui.

## 2026-11-29 - Rincian audit melalui klik baris

- Sesuai koreksi pengguna, menghapus kolom/tombol Rincian. Klik baris Audit Trail membuka/menutup rincian di baris tambahan colspan5 selebar tabel; hanya satu rincian terbuka. Enter/Spasi didukung, aria-expanded dan fokuskeyboard tersedia, ikonpanah menunjukkan keadaan.
- Mengganti JSONpanjang pada satu sel dengan gridlabel/nilai 1/2/3kolom mengikuti lebar layar, tetap menampilkan seluruh field termasuk objek before/after. Tidak mengubah API/data/pagination/filter. Filefrontend: src/pages/Audit.vue; dokumentasi AUDIT_TRAIL.md diperbarui.
- Build1837modul dan git diff --check berhasil. Test otomatis ditunda sesuai aturanpersetujuan; pemeriksaanbrowser/responsif belum dilakukan.

## 2026-11-29 - Panah rincian audit di ujung kanan

- Memindahkan ikonpanah dari sampingAktivitas ke ujungkanan selterakhir (Hasil) Audit.vue, tanpa kolombaru. Klikbaris/keyboard dan detail tetap.
- git diff --check lulus. Build/test/browser tidak diulang untuk perpindahan ikon sederhana; test tetap menunggu persetujuan.

## 2026-11-29 - Retensi Audit Trail90hari

- Pengguna secaraeksplisit memilih90hari dan penghapusanotomatis. Menambah audit_retention.py: cleanup role_audit(created_at lebihlamadariUTCdatabase90hari), startup/non-test dan tiap1jam via lifecycleapp. Bounded10x1000baris/putaran, pg_try_advisory_xact_lock antarworker, SKIPLOCKED, timeoutlock1detik/statement5detik. Ledger/transaksi/tabelauditbisnislain tidak disentuh; role_audit termasukrequest dan perubahanrole mengikuti90hari.
- Summary audit_retention dicatat atomik hanya jika adahapusan, berisi retention_days/deleted_count tanpa datauser; loggerfail aman dan retry1jam. Task dibatalkan saatshutdown; servermati cleanup tertunda sampairestart. Backlog lebih10ribu dilanjutkan putaranberikutnya.
- BackupDB penuhsebelumpenerapan: data/backups/before_audit_retention_20261129T072752Z.dump(6150881byte). Migration045 menambah indekscreated_at/id; diterapkan revision045,indeksada. Penerapancleanup0barisdihapus/0expiredtersisa, tidak adacatatanlebih90hari saatdiperiksa. Data90hariterakhir tetap.
- Audit.vue menampilkan keterangansimpan90hari dan labelsummarypembersihan. Buildfrontend1837modul, py_compilemodule/main/migration/test, importapp dan diffcheck lulus. Tiga regressiontestretensi disiapkan(batas90hari/batch/lock/ringkasan), tidakdijalankan karena belumpersetujuantest. Browserbelumdiperiksa. docs/AUDIT_TRAIL.md, README dan DATABASE_STRUCTURE diperbarui.

## 2026-11-29 - Reset data ke baselineBEI/IHSG/login

- Pengguna meminta cleanupselainBEI/YahooIHSG/login. Backupfullcustom dibuat dan katalogpg_restoreterbaca: data/backups/before_bei_only_reset_20261129T073531Z.dump(6151283byte), diabaikanGit. Menyusun whitelist/dryrun dan menerapkan scripts.database.reset_to_bei_baseline dalam transaksi dengan locktable, perbandinganfingerprintdatadilindungi dan verifikasitabelkosong. Tidakmengubahschema/sequence/tabel/view/kontrakAPI.
- Dihapus3125baris: sinyal2835, berita200, kalender24, datapribadiportofolio(10akun/7transaksi/16mutasikas/6posisi/16audit),paper(1akun/1order/1posisi),favorit3,statusproviderlama5. Scope resetdataset sudah dijelaskan sebelumapply, bukanperbaikanposisimelaluipenghapusanhistori.
- Dipertahankan persis:BEI209184baris,master945emiten,IHSGYahoo241baris,login1akun/role/permission/sesi/setting,formula13,AuditTrail danmetadataAlembic. Verifikasiterakhir0harga nonYahoo/nonIHSG, tabeltargetkosong; auditdatabase_cleanup1catatan. Hash/countdatadilindungi cocoksebelum/sesudah. Yahoo adapter danCLIsudah membatasi^JKSE, tidakmengubahprovider. Cachebrowserperlumemuatulang. Modulberita/kalender tidakdinonaktifkan; operator dapatmengisinya lagi.
- Bukti docs/DB_BEI_BASELINE_PLAN_2026-11-29.json, DB_BEI_BASELINE_RESET_2026-11-29.json dan panduanDB_BEI_BASELINE_RESET.md termasukrestorekebackupDBterpisah. py_compilescript/diffchecklulus; testotomatis/buildtidakdijalankan karena tugasoperasidatadanbelumadapersetujuantest. Tidakmencetakkredensial/token/isinilaikeuangan.

## 2026-11-29 - Registry Model menjelaskan kekurangan data

- Mengganti paragraf training/metrik lama dan pesan kosong Registry Model dengan tabel status data: histori BEI, koneksi BEI ke trainer, IHSG Yahoo, saham pada jalur training, model terlatih, berita, kalender, dan fundamental. Komponen ModelDataReadiness memakai jumlah aktual dari endpoint /models/readiness; tersedia loading, error, denied dan retry. Fundamental dijelaskan sebagai pelengkap, bukan syarat model teknikal.
- Endpoint baru tetap memerlukan model.manage dan dipasang sebelum /{model_id}. Inventaris satu snapshot query read-only; tidak menyalin harga, training atau mengubah model. Threshold 125 sesi hanya cakupan awal, bukan jumlah sampel point-in-time valid atau kelayakan produksi. Flag integrasi menjelaskan input trainer saat ini.
- Verifikasi database: BEI 209184 baris/218 sesi/965 simbol; 959 saham memiliki minimal 125 sesi; IHSG 241; saham pada jalur trainer lama dengan cakupan minimal 0; news/calendar/fundamental/model masing-masing 0 setelah reset. Ketiga input BEI/news/calendar belum terhubung ke trainer.
- Build frontend 1838 modul berhasil; koreksi istilah jumlah saham sesudahnya hanya teks. node --check services/models.js, py_compile backend dan git diff --check lulus. Tiga test endpoint/permission/cakupan disiapkan, belum dijalankan sesuai aturan persetujuan. Browser/light-dark/responsif belum diperiksa. FRONTEND_ARCHITECTURE dan ML_BACKTESTING diperbarui.

## 2026-11-29 - Dashboard menunjukkan kebutuhan pembaruan data

- Menambahkan ringkasan harian memakai ulang DataStatus.vue: BEI, IHSG Yahoo, Berita, Kalender Ekonomi, Market Intelligence dan Fundamental. Ada frekuensi/status, tanggal data terakhir, pembaruan berhasil terakhir, hitungan proses perlu perhatian dan tautan menu sesuai permission. IHSG/fundamental diberi petunjuk operator karena menu belum punya tombol pengambilan/impor tersebut. Tidak memanggil provider atau mengimpor otomatis.
- Endpoint /system/data-status ditambah checked_at serta maintenance enam domain dalam satu query snapshot; latest_import/gdelt/providers lama dipertahankan. Data BEI dan IHSG difilter ke sumber yang benar, kalender memisahkan tanggal jadwal dari fetched_at, berita memakai source_seen_at aktual. Verifikasi query read-only: BEI/IHSG hingga27November2026, news/calendar/intelligence/fundamental kosong setelah reset; status Yahoo terakhir berhasil27November.
- Aturan frontend ada di shared/dataMaintenance.js. Hari bursa/cutoff17.30WIB memakai kalender bersama yang dipindahkan dari useImportAlerts tanpa perubahan; weekend/libur tidak menjadi impor terlambat palsu dan tahun kalender tidak didukung ditandai perlu pemeriksaan. Berita/kalender melihat last_success hariWIB, termasuk berhasil0insert; gagal/running dan data belum ada ditampilkan. Fundamental tidak dianggap wajib harian. Status dibaca ulang saat aktivasi/Periksa status/Perbarui Dashboard, bypass cache dan tetap memiliki loading/empty/error/denied states.
- File utama: Dashboard.vue, DataStatus.vue, services/system.js, shared/dataMaintenance.js, shared/marketCalendar.js, useImportAlerts.js dan backend system/repository.py. Lima test frontend serta dua test backend disiapkan, belum dijalankan sesuai aturan persetujuan. Build dan pemeriksaan sintaks/diff dicatat sesudah validasi akhir. Browser/light-dark/responsif belum diperiksa; tidak menambah dependency atau mengubah skema/data.
- Validasi akhir tugas Dashboard: build frontend1842modul berhasil, node --check helper/kalender/service berhasil, py_compile backend/test dan diffcheck kedua repository lulus. Tidak menjalankan tujuh test yang disiapkan; pemeriksaan browser/light-dark/responsif belum dilakukan.

## 2026-11-29 - Perbaikan Dashboard tertahan pada Memuat ringkasan pasar

- Mereproduksi error render di Edge menggunakan halaman diagnosis sementara, aplikasi Vue asli, akun contoh dan respons API yang diisolasi: DataStatus membaca status.checked_at saat status masih null/state idle sebelum onMounted. Error lanjutan patch Vue membuat teks Memuat ringkasan pasar tertinggal walau request grafik selesai. Query status DB nyata dan helper status dapat dibaca tanpa error; tidak ada query DB tertahan saat diperiksa.
- Perubahan kecil di DataStatus.vue: state idle ikut menampilkan loading dan isi status hanya dirender saat state ready serta status tersedia. Tidak menambah timeout/merombak pemuatan grafik karena akar masalah render sudah ditemukan.
- Diagnosis browser sesudah perbaikan menunjukkan Dashboard dan tabel enam status tampil, request data-status dijalankan, serta errors kosong. Browser memakai profil Edge sementara dan mock API pasar/login, dengan metadata status read-only; bukan pemeriksaan login pengguna nyata. Seluruh file/halaman diagnosis dan profil sementara sudah dihapus; tidak membuat sesi atau mengubah DB.
- Build frontend1842modul dan diffcheck berhasil. Regression test initial render SSR ditambahkan di tests/data-status-render.test.js; sintaks diperiksa, test otomatis belum dijalankan sesuai aturan persetujuan. Pemeriksaan responsif/light-dark menyeluruh belum dilakukan.

## 2026-11-29 - Pembaruan data di bawah Dashboard

- Memindahkan komponen DataStatus dari setelah heading/banner ke paling bawah Dashboard, sesudah ringkasan saham dan grafik. Fungsi refresh, status data dan permission tetap.
- git diff --check lulus. Build/test/browser tidak diulang untuk perpindahan komponen saja; test otomatis tetap menunggu persetujuan pengguna.

## 2026-11-29 - Tautan tindak lanjut tanpa underline

- Merapikan RouterLink pada kolom Tindak Lanjut DataStatus dengan inline-flex/font-semibold dan menghapus underline. Warna/fokus memakai token tema, efek hover ringan tetap tersedia. Tidak mengubah tujuan tautan atau permission.
- git diff --check lulus. Build/test/browser tidak diulang untuk perubahan class presentasi kecil; test otomatis tetap menunggu persetujuan.

## 2026-11-29 - Status belum tersedia berwarna merah

- Mengubah tone status Belum tersedia pada ringkasan pembaruan Dashboard menjadi error, sehingga memakai token merah tema. Status data yang ada tetapi perlu pembaruan tetap memakai tone attention. Tidak mengubah logika pengambilan data.
- node --check helper dan git diff --check lulus. Build/test/browser tidak diulang untuk perubahan tone kecil; test otomatis tetap menunggu persetujuan.

## 2026-11-29 - Scroll kembali ke atas saat berpindah menu

- Laporan pengguna: tautan Impor BEI, Hitung Analisis dan Lihat Laporan dari bagian bawah Dashboard membuka menu dengan posisi scroll bawah. Area main.app-content dipakai bersama antarhalaman, sehingga scroll kontainer diwariskan.
- AppLayout.vue sekarang menyimpan ref main dan mengembalikan scrollTop/scrollLeft ke0 sesudah route.path berubah/render. Berlaku untuk seluruh tautan lintas menu/sidebar; query pada menu yang sama dan data KeepAlive tetap mengikuti perilaku sebelumnya.
- Build frontend1842modul dan git diff --check berhasil. Test otomatis ditunda sesuai aturan persetujuan; pemeriksaan browser khusus navigasi ini belum dijalankan. FRONTEND_ARCHITECTURE diperbarui.

## 2026-11-29 - Periksa status mempertahankan tinggi panel

- Laporan pengguna: Periksa status membuat Dashboard meloncat ke atas. Saat refresh, state loading sebelumnya melepas tabel sehingga tinggi halaman menyusut dan scroll kontainer ikut terjepit ke atas.
- DataStatus.vue kini memakai busy terpisah untuk refresh; tabel/data sebelumnya tetap dirender selama request. Loading penuh hanya untuk pemuatan awal. Kegagalan refresh menampilkan pesan dengan data sebelumnya; permission403 tetap menghapus data dan menampilkan denied. Submit ganda tetap dicegah.
- Build frontend1842modul dan git diff --check berhasil. Test otomatis ditunda sesuai aturan persetujuan; pemeriksaan browser khusus scroll refresh belum dijalankan.
