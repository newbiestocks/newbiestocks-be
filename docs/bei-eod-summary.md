# BEI public EOD summary

## Scope
This dataset stores the public IDX daily stock summary as a distinct data product. It is not an intraday feed and is not a complete OHLCV bar: the public summary does not guarantee an Open value or transaction-by-transaction sequence.

## Source and ingestion
- Source page: https://www.idx.co.id/id/data-pasar/ringkasan-perdagangan/ringkasan-saham
- Ingest only files explicitly downloaded/exported from the official IDX page by an operator.
- Do not scrape/crawl the IDX website or bypass access controls.
- Preserve the original file and record the source URL and fetch timestamp with each imported batch.
- Validate and normalize all rows before writing; use idempotent upserts by symbol/date/source.

## Data contract
The authenticated `GET /api/v1/market/bei-eod/dates` endpoint returns stored market dates, newest first. It accepts `limit` (1–500) and `offset` and requires the existing market-view permission. It does not fetch external data.

Available fields are stored independently: open, high, low, close, change value, volume, transaction value, and frequency. Open is taken from the workbook's Open Price field; zero is treated as unavailable. Fields absent from the source file remain NULL. Never infer Open, intraday ticks, candle sequences, or price timestamps from EOD summary data.

## Product rules
- Market Intelligence may summarize historical issuer advances and declines using stored close and change values; observations retain the import-time cutoff, and no SMA-based regime is inferred. Portfolio and Paper Trading may display the latest stored BEI closing prices as references without changing valuation or execution inputs.
- BEI remains the primary source. API.co.id and Yahoo Finance are reference-only and must not overwrite this table.
- EOD summary rows must not be inserted into `market_close` or used to calculate OHLC technical indicators.
- Dashboard labels this data `BEI EOD` and displays market dates on the chart; fetched_at remains available in the stored data and API even when the dashboard does not display it.
- Dashboard stock chart reads the selected symbol's stored BEI EOD closing history, up to 100 recent observations. Its period filters use the latest imported BEI EOD trading dates, including the most recent date; `Terbaru` compares that date with the previous stored closing observation and does not mean today or intraday. The UI notes when available trading dates or symbol observations are insufficient. Missing and intraday data are not fabricated.
- Existing recap schedules and calculations are out of scope and must remain unchanged.
- Do not describe this dataset as realtime or 15-minute delayed.

## Operator workflow

### Import melalui menu Data Saham

Menu Data Saham > BEI EOD menyediakan tombol Impor di samping filter tanggal. Pilih tanggal perdagangan lalu pilih file CSV atau XLSX yang diunduh manual dari BEI, maksimal 5 MB. Nilai terbaru pada kolom `Tanggal Perdagangan Terakhir` di dalam file harus sama dengan tanggal pilihan; beberapa emiten boleh memiliki tanggal terakhir yang lebih lama. Jika kolom atau tanggalnya tidak tersedia, import ditolak karena tanggal file tidak dapat diverifikasi. Tinjau hasil validasi, lalu simpan. Baris yang sudah ada tidak ditimpa; baris yang ditolak harus diperbaiki sebelum penyimpanan. File harus memiliki satu tanggal serta kolom kode, penutupan, volume, dan frekuensi. File XLSX dengan rumus, makro, objek terbenam, atau tautan eksternal ditolak. Format dan isi diperiksa, tetapi pemeriksaan ini tidak membuktikan keaslian file; operator tetap harus memilih file dari BEI. File tidak dijalankan dan tidak disimpan permanen oleh jalur impor ini.

Import BEI EOD melalui menu maupun CLI menolak tanggal pasar Sabtu dan Minggu. Pemeriksaan ini tidak mencakup libur bursa yang jatuh pada hari kerja atau perubahan jadwal khusus; periksa pengumuman BEI untuk tanggal tersebut. Pemilihan tanggal historis yang sudah tersimpan untuk dilihat tetap tersedia.

Karena data pasar digunakan bersama, endpoint `POST /api/v1/market/bei-eod/import` memerlukan sesi, origin yang diizinkan dan permission `role.manage` (default Super Admin), termasuk untuk preview. Endpoint membaca body file mentah dengan query `extension=csv|xlsx`, `preview=true|false`, dan `market_date` yang wajib diisi agar dapat memeriksa kolom tanggal. Request lama yang tidak memiliki tanggal atau file tanpa kolom tersebut kini ditolak untuk mencegah data salah tanggal. Tidak ada akses provider atau migrasi database. Menu menampilkan kesalahan jika akun tidak memiliki izin.

1. Download the official BEI ringkasan saham file manually and keep the original file unchanged for audit.
2. Validate the file first; this command must not write to PostgreSQL:

```bash
python -m scripts.market.import_bei_eod_summary "data/import/Ringkasan Saham-YYYYMMDD.xlsx" --dry-run
```

3. Review the valid/rejected row counts and sample rejected-row reasons. Do not proceed if the workbook headers or market date are not recognized.
4. Apply database migrations from the backend repository root:

```bash
alembic upgrade head
```

5. Import only after a successful dry-run and migration:

```bash
python -m scripts.market.import_bei_eod_summary "data/import/Ringkasan Saham-YYYYMMDD.xlsx"
```

If the workbook has no trade-date column, pass the date explicitly with `--date YYYY-MM-DD`. The importer accepts CSV, XLSX, and XLSM; CSV delimiters comma, semicolon, tab, and pipe are detected. It requires a close price for traded rows, validates high/low/close consistency, and only accepts source URLs on the official `idx.co.id` domain. For rows with zero volume, transaction value, and frequency, zero high/low values are treated as BEI no-trade sentinels and stored as NULL; a reported close of zero in that same no-trade case is stored as NULL. Reported nonzero close values are preserved.

Never run the write import against production until the operator has reviewed the source file and dry-run output. The migration and import are intentionally separate operations.

## Kebijakan sumber dan screener (2026-11-28)

Saham hanya memakai `bei.public.eod`. Yahoo dibatasi ke IHSG `^JKSE`; API.co.id dinonaktifkan sebelum network/kuota. Migrasi 035 menghapus tabel preferensi provider lama dan membatasi `market_close` ke IHSG Yahoo. Tabel bersama lain tetap tersedia untuk kompatibilitas; data harga dan snapshot provider saham lama sudah dibersihkan dengan backup.

`POST /api/v1/screener/bei-eod` memerlukan sesi, `market.view`, dan origin yang diizinkan. Body: `market_date` opsional (default tanggal BEI terbaru), `min_price`, `max_price`, `min_change_pct`, `min_value`, `min_frequency`, `min_volume_ratio`, `rising_20`, `closing_breakout_20`, `offset` (50 hasil per halaman). Semua filter digabung AND. Endpoint screener lama mengembalikan 410 setelah otorisasi.

Perubahan harian = change_value / (close_price - change_value) * 100 bila pembanding positif. Rasio volume = volume terbaru / rata-rata 20 tanggal sebelumnya; nol volume tetap dihitung dan pembagi nol menghasilkan NULL. Return 20 sesi membandingkan close dengan tanggal paling awal dari 21 tanggal BEI terimpor. Breakout di sini hanya melewati penutupan tertinggi 20 tanggal sebelumnya, bukan intraday high. Semua metrik 20 sesi memerlukan observasi lengkap; data kosong tidak diisi. Periode berarti tanggal impor yang tersedia, bukan verifikasi kelengkapan seluruh kalender bursa. Harga belum disesuaikan corporate action. Tidak memakai OHLC indicator engine, ML, sumber eksternal, atau probabilitas.

Query dibatasi 21 tanggal sumber dan timeout 8 detik; tidak ada snapshot tambahan atau scheduler baru. Perhitungan dilakukan saat tombol screener dijalankan, bukan background kontinu. `fetched_at` tetap dikembalikan. Ini screening historis, bukan backtest point-in-time atau rekomendasi otomatis.

Backtest baru belum tersedia di menu karena engine lama masih memerlukan sumber harga yang telah dihentikan. Riwayat simulasi, ledger, akun, dan portofolio dipertahankan. Penyesuaian engine backtest/valuasi trading bukan bagian migrasi sumber ini.


## Query/storage bersama (2026-11-29)

Migrasi 037_shared_bei_history menambah ordinary SQL view bei_price_history di atas bei_eod_summary, tanpa menyalin baris. Histori tetap satu baris per symbol/market_date/source, dilindungi unique constraint. Master saham dan hasil analisis terkini tetap terpisah; JSON adalah format respons API, bukan pengganti histori relational. Snapshot lama tidak dihapus.

app/modules/market/bei_queries.py memusatkan query symbol/source/start/end/available_by/limit/offset dengan parameter SQL, allowlist projection dan timeout8detik. Daftar Data Saham dan indikator memakai fungsi ini; aggregate Screener, breadth/coverage, publikasi sinyal serta valuasi daftar Portofolio membaca view yang sama. Timestamp publikasi BEI tetap null; fetched_at adalah waktu impor, dan cutoff historis tidak dihilangkan. Field/API yang sudah ada tetap kompatibel.

Audit saat migrasi: 209.184 observasi unik/218 sesi/965 kode historis, 74MB termasuk indeks; tidak ada duplikasi. Hasil analisis terkini945, arsip1890. Tidak ada harga, transaksi atau akun pengguna yang dihapus. Dokumen audit: DB_STORAGE_AUDIT_2026-11-29.json.
