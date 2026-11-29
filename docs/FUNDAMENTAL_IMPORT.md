# Impor fundamental dengan provenance

## Sumber data yang layak digunakan

Untuk penggunaan tanpa biaya provider API, gunakan laporan keuangan/keterbukaan informasi yang benar-benar dipublikasikan oleh emiten atau kanal resmi IDX, lalu catat sumber dokumennya. IDX menyediakan taksonomi XBRL dan kanal laporan, tetapi ketersediaan publik dokumen tidak otomatis memberikan hak untuk melakukan redistribusi massal. Periksa ketentuan penggunaan sebelum mempublikasikan ulang data.

API fundamental TICMI memerlukan kredensial berdasarkan kerja sama. Endpoint fundamental Api.co.id juga tidak termasuk paket Free yang telah dikonfirmasi. Jangan mengisi data dengan nilai perkiraan, hasil scraping tanpa dasar izin, atau angka yang diambil dari dataset yang lisensinya tidak jelas.

## Format CSV

Header wajib:

```csv
symbol,fiscal_period,metric,value,unit,source,source_url,available_at
```

Header opsional: `fetched_at`.

Definisi:
- `symbol`: kode emiten IDX.
- `fiscal_period`: tanggal akhir periode laporan dalam format `YYYY-MM-DD`, bukan tanggal unduh.
- `metric`: salah satu metrik yang didukung importer, misalnya `revenue`, `net_income`, `assets`, `liabilities`, `equity`, `eps`, `per`, `pbv`, `roe`, `der`, `revenue_growth`, `earnings_growth`, atau `dividend`.
- `value`: angka persis sesuai dokumen; jangan mengubah satuan tanpa mencatat konversi secara konsisten.
- `unit`: satuan yang benar-benar dipakai, misalnya IDR, juta IDR, %, atau x.
- `source`: label sumber yang stabil dan jelas, misalnya nama penerbit atau nama kanal dokumen.
- `source_url`: URL HTTP(S) menuju dokumen atau halaman keterbukaan spesifik, bukan URL homepage generik.
- `available_at`: waktu publikasi dokumen yang dapat diverifikasi, ISO-8601 dengan zona waktu. Jangan memakai tanggal akhir periode sebagai tanggal publikasi.
- `fetched_at` (opsional): waktu file/dokumen diambil, ISO-8601 dengan zona waktu. Jika kosong, database mengisi waktu impor.

## Validasi dan impor

Preview tanpa mengubah database:

```powershell
.\.venv\Scripts\python.exe -m scripts.importers.import_fundamentals .\data\fundamentals.csv --dry-run
```

Batasi satu label sumber:

```powershell
.\.venv\Scripts\python.exe -m scripts.importers.import_fundamentals .\data\fundamentals.csv --source "IDX Official Filing" --dry-run
```

Jika ringkasan sudah diverifikasi, jalankan tanpa `--dry-run` untuk menyimpan. Konflik dengan unique key yang sudah ada dilewati, bukan ditimpa.

Importer menolak simbol/metrik tak dikenal, nilai non-finite, unit kosong, timestamp tanpa timezone, URL tidak valid, tanggal periode masa depan, waktu pengambilan sebelum waktu publikasi, dan duplikat yang memiliki nilai/provenance berbeda. Baris duplikat identik di dalam satu file dihitung satu kali. Maksimum 10.000 observasi unik per file.

## Point-in-time dan keterbatasan

`available_at` adalah kapan informasi benar-benar tersedia bagi publik; `fetched_at` adalah kapan data diambil dan disimpan. Keduanya diperlukan agar historical backtest tidak memakai informasi yang belum tersedia pada tanggal simulasi. Jika waktu publikasi yang tepat tidak diketahui, jangan mengarang jam; cari waktu resmi atau tandai dan verifikasi sebelum impor.

Importer belum mengekstrak XBRL/PDF secara otomatis. Ekstraksi tetap memerlukan mapping taxonomy/akun per sektor dan rekonsiliasi satuan, laporan konsolidasian vs tersendiri, serta restatement. Jangan menganggap nama akun yang mirip selalu memiliki definisi sama.


## Tampilan menu saat data belum tersedia (2026-11-28)

Menu Fundamental tetap tersedia untuk menjelaskan status sumber. Saat discovery sumber fundamental kosong, filter pencarian dinonaktifkan dan tabel menampilkan keadaan kosong; BEI EOD tidak digunakan untuk membuat rasio atau skor. Setelah laporan valid diimpor, filter sumber, ringkasan, skor heuristik dan riwayat membaca endpoint yang sama seperti sebelumnya. Tanggal ditampilkan dalam WIB dan angka diformat Indonesia tanpa mengonversi nilai desimal sumber ke floating point. Tabel ringkasan/riwayat memakai komponen bersama dengan scroll horizontal internal. Ini hanya perapian UI, bukan pengaktifan kalkulator laporan offline.
