# AGENTS.md --- Codex Operating Rules

## 1. Wajib dibaca

Sebelum mengubah kode, baca: - `../idx-stock-analyzer-codex/PROJECT_CONTEXT.md` -
`docs/DEVELOPMENT_LOG.md` - Dokumen arsitektur yang relevan dengan
pekerjaan - `README.md` dan konfigurasi proyek yang sudah ada

Jika repository telah memiliki konvensi atau implementasi yang berjalan,
inspeksi dahulu. Jangan menimpa struktur tanpa alasan.

## 2. Prinsip non-negotiable

1.  Multi-user dan isolasi data adalah persyaratan keamanan utama.
2.  Terapkan authorization di backend; menyembunyikan menu di frontend
    bukan kontrol keamanan.
3.  Tahap awal hanya rekomendasi dan Paper Trading. Jangan membuat real
    broker order atau real-money execution.
4.  Free First: jangan menambahkan provider berbayar, subscription, atau
    API key berbayar tanpa persetujuan eksplisit.
5.  Jangan menyebut data realtime jika sumber tidak menjamin realtime.
    Simpan provider, timestamp, dan status realtime/delayed/historical.
6.  Jangan meletakkan secret, API key, atau credential di frontend atau
    repository.
7.  ML tidak menentukan lot secara mandiri. Semua usulan ukuran posisi
    harus melewati deterministic Risk Engine.
8.  Hindari look-ahead bias pada backtest dan training.
9.  Jangan membuat komponen UI duplikat. Cari komponen yang sudah ada
    sebelum membuat komponen baru.
10. Jangan hardcode warna, typography, atau design token pada halaman
    fitur.
11. Pisahkan Views, Components, Composables, Stores, Services, dan
    backend business logic.
12. Jangan menambahkan dependency tanpa alasan dan catatan
    manfaat/biaya.
13. Jangan membuat perubahan destruktif pada database atau data pengguna
    tanpa rencana migrasi dan persetujuan.
14. Jangan mengubah kontrak API yang sudah dipakai tanpa dokumentasi,
    kompatibilitas, dan persetujuan.
15. Jangan mengerjakan semua modul sekaligus. Ikuti roadmap dan batas
    fase.

## 3. Workflow setiap tugas

1.  Periksa status repository, branch, file, dan test yang tersedia.
2.  Ringkas pemahaman tugas, dependensi, dan risiko.
3.  Tentukan file yang akan diubah sebelum implementasi.
4.  Implementasikan perubahan sekecil mungkin.
5.  Jalankan formatter, lint, type/static checks jika tersedia, serta
    test relevan.
6.  Periksa diff untuk memastikan tidak ada perubahan tak terkait.
7.  Perbarui `docs/DEVELOPMENT_LOG.md` dan dokumentasi terkait.
8.  Laporkan ringkasan, file berubah, test yang dijalankan, hasil, dan
    pekerjaan tersisa.

Jangan mengklaim test lulus jika tidak benar-benar dijalankan. Jika
lingkungan tidak mendukung test, sebutkan dengan jelas.

## 4. Frontend rules

-   Vue 3 Composition API dan pola proyek yang telah dipilih.
-   Gunakan Pinia untuk shared state dan Vue Router untuk navigasi.
-   Gunakan komponen reusable dari `components/`.
-   Komponen presentational menerima data melalui props/slots dan
    mengirim interaksi melalui emits.
-   API call dilakukan melalui `services/`, bukan disebar pada setiap
    page/component.
-   Reusable frontend logic ditempatkan di `composables/`.
-   Hindari satu file/page/komponen yang terlalu besar.
-   Sediakan loading, empty, error, success, dan permission-denied
    states.
-   Dark/light mode harus menggunakan design tokens.
-   Layout harus diuji pada mobile, tablet, laptop, dan desktop lebar.
-   Jangan menyebabkan horizontal overflow seluruh halaman; tabel boleh
    memiliki scroll internal.

## 5. Backend rules

- Rumus/query analisis pasar bersama berbasis SQL memakai tabel `formula` dan
  executor `app/db/formula.py`. Tambahkan nama tetap, kontrak parameter/kolom,
  seed Alembic dan test; jangan menggandakan SQL runtime di setiap modul atau
  hanya menyimpan definisi yang tidak dipakai. Lihat `docs/FORMULA.md`.
- Authorization, isolasi pemilik akun, ledger dan batas Risk Engine tetap
  diperiksa backend; tidak menerima nama formula atau SQL bebas dari client.

-   FastAPI dengan pemisahan API routers, schemas, services,
    repositories, models, providers, dan engines.
-   Validasi input menggunakan Pydantic.
-   Database access melalui repository/service sesuai pola proyek.
-   Semua endpoint privat memeriksa autentikasi dan permission.
-   Semua query data personal dibatasi oleh user/tenant scope dari
    identitas terautentikasi, bukan user_id bebas dari request.
-   Gunakan SQLAlchemy dan Alembic migrations.
-   Simpan waktu secara konsisten; gunakan UTC untuk timestamp teknis
    dan konversi tampilan ke `Asia/Jakarta`.
-   Terapkan pagination, filtering, timeout, retry, rate limit, dan
    error handling yang sesuai.

## 6. Provider rules

-   Gunakan interface/adapter per kategori provider.
-   Provider harus dapat diaktifkan/dinonaktifkan melalui konfigurasi.
-   Simpan provenance: provider, fetched_at, source_timestamp,
    data_status, dan sync status.
-   Hormati terms of service, kuota, rate limits, dan lisensi.
-   Jangan melakukan scraping yang melanggar ketentuan sumber.
-   Kegagalan provider tidak boleh merusak data historis atau
    menghentikan aplikasi.
-   Gunakan cache dan scheduled ingestion; jangan request provider
    berulang setiap page view.

## 7. AI/ML and financial safety

-   Semua rekomendasi bersifat informasi/dukungan keputusan, bukan
    jaminan hasil.
-   Tampilkan alasan, timeframe, timestamp, data freshness, dan versi
    model.
-   Bedakan score, confidence, dan probability. Score bukan probability.
-   Probability/confidence numerik hanya ditampilkan setelah calibration
    dan out-of-sample validation.
-   Simpan model version, feature version, training cutoff, dan
    evaluation metrics.
-   Gunakan time-aware split/walk-forward validation.
-   Backtest memperhitungkan fee, slippage, lot size, liquidity, dan
    corporate actions bila datanya tersedia.
-   Jangan memakai informasi yang belum tersedia pada waktu simulasi.
-   Risk Engine deterministik memvalidasi modal, stop loss, fee,
    exposure, cash, dan batas risiko.
-   Hindari rekomendasi otomatis hanya berdasarkan satu berita atau satu
    indikator.

## 8. Database and migrations

-   Semua perubahan schema harus melalui Alembic migration.
-   Migration harus dapat ditinjau dan memiliki downgrade yang masuk
    akal bila memungkinkan.
-   Tambahkan index dan constraints berdasarkan query/use case.
-   Gunakan Decimal/Numeric untuk nilai uang dan harga; hindari floating
    point untuk ledger keuangan.
-   Paper trading ledger harus dapat diaudit dan direkonsiliasi.
-   Jangan menghapus transaksi historis untuk memperbaiki posisi;
    gunakan transaksi koreksi/audit.

## 9. Secrets and configuration

-   Sediakan `.env.example` tanpa secret sungguhan.
-   `.env` tidak boleh di-commit.
-   Validasi konfigurasi saat startup.
-   Secret provider hanya di backend.
-   Pisahkan system defaults dan user overrides.
-   Catat perubahan konfigurasi penting dengan actor, waktu, dan versi.

## 10. Definition of Done

Fitur selesai hanya jika: - implementasi sesuai spesifikasi; -
permission dan user isolation diuji; - loading/empty/error states
tersedia; - dark/light dan responsive diperiksa untuk UI; - test relevan
dijalankan; - dokumentasi dan development log diperbarui; - tidak ada
secret atau data sensitif dalam diff/log; - keterbatasan yang belum
selesai dilaporkan.

## 11. Stop and ask

Berhenti dan minta keputusan pengguna jika: - diperlukan provider
berbayar; - diperlukan lisensi atau akses data yang belum disetujui; -
perubahan mengaktifkan real trading; - diperlukan perubahan besar pada
arsitektur/kontrak; - ada risiko kehilangan atau migrasi data
destruktif; - ada ambiguitas yang mengubah perilaku bisnis secara
material.
