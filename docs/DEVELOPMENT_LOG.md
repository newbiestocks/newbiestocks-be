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


## 2026-11-26 — Cakupan CI trailing stop

- Menambahkan eksekusi `tests/test_position_trailing.py` pada Backend CI setelah seluruh migrasi diterapkan ke database PostgreSQL disposable. Dua skenario parametrik memvalidasi lifecycle Paper dan Portfolio, autentikasi/origin, isolasi pemilik, monotonic peak/stop saat ATR berubah, serta siklus baru setelah posisi ditutup dan dibuka kembali.
- File diubah: `.github/workflows/bei-eod-ci.yml` dan `docs/DEVELOPMENT_LOG.md`. Tidak ada perubahan schema, database lokal/production, provider, atau scheduler.
- Hasil test belum tersedia pada saat perubahan ini dicatat; harus menunggu GitHub Actions untuk commit ini. Frontend CI saat ini tetap menjalankan instalasi dependensi dan production build saja; belum ada runner test komponen/browser di repository, sehingga interaksi UI trailing stop belum tervalidasi otomatis.
- Berikutnya: periksa hasil Backend CI, lalu tentukan strategi test frontend tanpa menambah dependency atau mengubah lockfile secara tidak terverifikasi.


## 2026-11-26 — Redaksi diagnostik provider dan regresi backend penuh

- Audit menemukan runner batch menyimpan potongan mentah stdout/stderr subprocess provider ke laporan JSON, bertentangan dengan perlindungan diagnostik yang sudah ada.
- Mengubah laporan agar hanya menyimpan diagnostik allowlist dari `provider_diagnostic`: output mentah tidak disimpan, kode HTTP yang berguna untuk diagnosis tetap dipertahankan. Berlaku untuk proses normal, timeout, dan kegagalan peluncuran subprocess.
- Memperluas Backend CI agar menjalankan seluruh `pytest -q` setelah `alembic upgrade head`, sehingga cakupan tidak terbatas pada importer dan trailing stop.
- Validasi perubahan menunggu GitHub Actions pada commit ini. Tidak menjalankan provider, tidak memakai API key/kuota, dan tidak mengaktifkan scheduler.


## 2026-11-26 — Perbaikan regresi penuh

- Backend full-suite pada commit 82fd570 menemukan 5 kegagalan dari 137 test: cookie secure pada HTTP TestClient, ekspektasi unit lama untuk systemd, diagnostik timeout/OS error, serta batch lock yang tidak lagi tersedia pada runner.
- Memperbaiki konfigurasi cookie khusus CI agar sesuai origin HTTP lokal; menyesuaikan test systemd dengan arsitektur scheduler dan health checker saat ini; mempertahankan informasi timeout terstruktur tanpa menyimpan output provider mentah; mengubah ekspektasi OSError menjadi diagnostik tersanitasi.
- Mengembalikan advisory lock batch lintas proses/host di runner agar eksekusi manual dan terjadwal tidak saling tumpang tindih.
- Hasil validasi ulang menunggu CI. Provider tidak dijalankan dan scheduler production tetap nonaktif.


## 2026-11-27 — Backend full regression lulus

- GitHub Actions run #67 untuk commit `3e3c1ebe3de5d6505253eb3994a6d28836fedf81` berhasil.
- Seluruh backend regression suite setelah migrasi PostgreSQL disposable: **137 passed, 0 failed**, 3 warnings, 11.50 detik.
- Dry-run workbook resmi BEI, validasi migration chain, import workbook ke database CI disposable, dan repository readback juga lulus.
- Ini memvalidasi backend pada CI; tidak menggantikan browser QA frontend atau validasi data historis untuk seluruh simbol. Tidak ada database production, provider sync, atau scheduler production yang dijalankan.
