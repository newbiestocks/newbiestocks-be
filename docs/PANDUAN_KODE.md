# Panduan pemeliharaan newbiestocks

Dokumen ini menjelaskan alur utama dan lokasi kode. Untuk spesifikasi awal, baca folder `../../idx-stock-analyzer-codex`. Dokumentasi operasional dan batasan fitur saat ini tersedia di `../README.md` dan `DEVELOPMENT_LOG.md`.

## Struktur

- `app/main.py`: membuat FastAPI, memasang CORS, mendaftarkan router, dan menyediakan health/readiness.
- `app/core/config.py`: memilih environment dari `.env` dan memvalidasi konfigurasi. `app/core/security.py`: hash password dan token sesi.
- `app/db/connection.py`: membuat SQLAlchemy engine. Engine digunakan bersama oleh repository.
- `app/modules/<fitur>/route.py`: menerima permintaan HTTP dan memanggil service. `schema.py`: memvalidasi input. `service.py`: aturan dan permission. `repository.py`: query dan transaksi database. Beberapa modul kecil hanya menggunakan file yang diperlukan.
- `migrations/versions/`: perubahan skema Alembic berurutan. Jangan mengubah tabel produksi secara manual; buat migrasi baru yang dapat ditinjau.
- `scripts/`: utilitas lokal. `logs/`: log backend. `.env`: konfigurasi rahasia; jangan bagikan atau commit.
- `../newbiestocks-fe/src/pages/`: halaman. `components/`: bagian UI. `services/`: request ke backend. `shared/`: fungsi UI bersama. `assets/styles/`: token dan layout. `router.js`: rute dan pemeriksaan sesi.

## Konfigurasi dan database

Database aplikasi lokal adalah `newbie_stocks`; `newbiestock_dev` adalah nama role PostgreSQL yang digunakan untuk mengaksesnya. `APP_ENV` memilih kelompok konfigurasi dalam `.env`. Nilai `TEST_DATABASE_URL` dikosongkan sesuai permintaan. Jangan mengarahkan test ke database aplikasi; pengujian database hanya boleh diaktifkan kembali dengan database terisolasi yang memang boleh dibuang.

Backend berjalan dari folder `newbiestocks-be` dengan `.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8011`. Frontend development dijalankan dari `newbiestocks-fe` dengan `npm.cmd run dev`. Lihat README untuk pengaturan dan perintah lengkap.

## Login dan hak akses

1. Halaman Login memakai `services/auth.js` untuk mengirim kredensial ke `app/modules/auth/route.py`.
2. `service.py` mengelola aturan sesi. `repository.py` mengakses akun dan sesi di PostgreSQL. `core/security.py` menyimpan hash, bukan password atau token mentah.
3. Backend mengambil identitas dari cookie sesi, bukan `user_id` yang dikirim browser. Permission diambil dari role yang tersimpan di database.
4. `app/modules/admin/` memeriksa `user.view`, `role.manage`, `user.update`, dan `system.audit` sesuai tindakan. Perubahan role, permission, dan status dicatat. UI menyembunyikan menu yang tidak relevan, tetapi backend tetap menjadi kontrol keamanan.
5. Super Admin pertama tidak dipilih otomatis. Proses bootstrap lokal dan batasannya dijelaskan di README.

## Data pasar, fundamental, dan berita

- `scripts.market.import_market` mengimpor penutupan historis CSV. `app/modules/market/` membaca harga, menghitung indikator dan menjalankan filter screener. Data diberi sumber, waktu sumber, waktu impor, dan label historis. Grafik menampilkan satu sumber pada halaman hasil aktif.
- `scripts.importers.import_fundamentals` mengimpor metrik berversi. Query `as_of` memeriksa waktu tersedia dan waktu impor sehingga data yang baru diimpor tidak dianggap telah tersedia di masa lalu.
- `scripts.importers.import_calendar` mengimpor jadwal dan sumber. Waktu UI dikonversi ke `Asia/Jakarta`; jadwal belum diperbarui otomatis.
- `scripts.news.sync_news` dan `scripts.news.news_worker` adalah proses terpisah untuk GDELT. Halaman berita membaca database, tidak memanggil provider pada setiap kunjungan. Koneksi GDELT nyata dari lingkungan pengembangan ini belum berhasil diverifikasi.

## Portofolio, risiko, dan simulasi

- `app/modules/portfolio/`: pencatatan manual milik pengguna. Repository mengunci portofolio sebelum menghitung saldo dan posisi, lalu menyimpan transaksi dalam satu transaksi database. Nilai uang menggunakan Decimal; pembelian memasukkan fee ke biaya perolehan dan penjualan memakai weighted average cost. Detail dan kekurangan ledger ada di README. Koreksi dilakukan dengan entri pembalik (`reversal_of`), bukan edit atau hapus; hanya transaksi terbaru per simbol yang bisa dibatalkan, dan setiap pembatalan dicatat di `portfolio_audit`.
- `app/modules/risk/`: kalkulator dan pemeriksaan risiko deterministik. Batas likuiditas dan harga dapat berupa input pengguna; sistem tidak mengklaim telah memverifikasi pasar.
- `app/modules/paper/`: akun, posisi, dan order simulasi terpisah. Tidak ada koneksi broker. Harga referensi manual, fee, slippage, dan batas akun digunakan dalam perhitungan; stop bukan order otomatis.
- `app/modules/backtest/`: SMA 5/20 terbatas. Sinyal menggunakan data yang telah tersedia sebelum hari simulasi. Hasil dan hash dataset disimpan per pengguna. Hasil tidak lengkap tidak menampilkan metrik total; asumsi dan keterbatasan tertera di README dan UI.

## Model dan notifikasi

- `app/modules/models/` dan `scripts.research.train_model`: registry dan baseline logistik untuk riset. Training berjalan di luar request web; fitur point-in-time, pemisahan waktu, purge dan metadata evaluasi dicatat. Model belum dikalibrasi atau digunakan sebagai sinyal.
- `app/modules/notification/`: notifikasi in-app, preferensi opt-in, audit preferensi, dan WebSocket. WebSocket hanya memberi sinyal perubahan; data diambil ulang melalui REST. Channel eksternal belum tersedia.

## Menambahkan fitur

1. Baca spesifikasi terkait dan cari modul/komponen yang sudah ada.
2. Tambahkan skema/input dan aturan di modul yang sesuai; jangan letakkan logika bisnis hanya di halaman Vue.
3. Tentukan permission backend dan selalu batasi data pribadi ke identitas sesi.
4. Bila skema berubah, tambahkan migrasi Alembic beserta downgrade yang sesuai dan jelaskan dampaknya.
5. Pastikan sumber serta waktu data dicatat, dan jangan menyebut data realtime tanpa jaminan sumber.
6. Perbarui README dan development log. Pengujian database saat ini dinonaktifkan; jangan jalankan test terhadap `newbie_stocks`.
