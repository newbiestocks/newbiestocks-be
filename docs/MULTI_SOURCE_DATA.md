# Pemilihan sumber data

## Prinsip

Sumber dipilih per jenis data. Harga harian, fundamental, berita, dan referensi emiten tidak harus berasal dari penyedia yang sama. Data dari dua sumber disimpan dengan ID sumber terpisah dan tidak ditimpa atau digabung tanpa aturan yang eksplisit.

## Sumber yang tersedia saat ini

- **Harga harian (OHLCV):** Api.co.id dan Yahoo Finance (`yahoo.finance`) dapat dipilih pada perintah sinkronisasi. Api.co.id Free memiliki kuota terbatas; Yahoo Finance melalui yfinance bukan API resmi, ditujukan untuk penggunaan personal/riset, dan tidak boleh digunakan untuk redistribusi atau produk komersial tanpa hak yang sesuai. Data Yahoo disimpan sebagai OHLCV raw (`auto_adjust=False`), bukan harga realtime.
- **Fundamental:** dapat berasal dari impor laporan/CSV. Kolom source dan source_url harus mengidentifikasi asal data sebenarnya. Data dari beberapa penerbit dapat dipilih dan dibandingkan, tetapi scoring tetap memisahkan sumber.
- **Yahoo Finance, dataset komunitas, dan IDX:** kandidat sumber tambahan, belum diaktifkan sebagai adapter otomatis dalam perubahan ini. Yahoo Finance menggunakan akses tidak resmi melalui library komunitas dan tidak boleh diasumsikan sebagai feed resmi atau real-time. Dataset pihak ketiga harus dicek lisensi, cakupan, tanggal pembaruan, dan definisi adjusted/raw. IDX menyediakan produk data resmi dengan skema lisensi; data publik tidak otomatis berarti API bebas untuk scraping/redistribusi.

## Sinkronisasi OHLCV dengan sumber pilihan\n\nApi.co.id (default): `python -m scripts.market.sync_market BBCA`. Yahoo Finance: `python -m scripts.market.sync_market BBCA --source yahoo.finance`. Tambahkan `--from YYYY-MM-DD` dan `--to YYYY-MM-DD` untuk rentang tanggal. Untuk Yahoo, tanggal akhir CLI inklusif. Tanpa rentang, masing-masing adapter mengambil histori default sekitar satu tahun. Yahoo Finance hanya data harian historis, bukan intraday/real-time; raw OHLC dapat menunjukkan gap saat stock split/dividen.\n\n## API daftar sumber

`GET /api/v1/market/sources?data_type=prices`

`GET /api/v1/market/sources?data_type=fundamentals`

Hanya menampilkan sumber yang benar-benar sudah mempunyai baris data. Response mencakup `id`, `label`, `records`, `first_period`, `latest_period`, dan `last_fetched_at`. Endpoint memerlukan sesi dan permission `market.view`.

Endpoint harga `GET /api/v1/stocks/{symbol}/prices?source=...` dan endpoint fundamental/summary/score menerima filter sumber. Jika filter kosong, data dari semua sumber ditampilkan sesuai perilaku endpoint.

## Aturan integritas

1. Jangan menggabungkan bar dari dua provider ke dalam satu indikator teknikal. Indikator dihitung per simbol dan sumber.
2. Jangan menggabungkan laporan fundamental lintas penerbit atau periode fiskal saat menghitung skor.
3. Simpan waktu sumber dan waktu pengambilan. Jangan mengubah EOD menjadi real-time.
4. Bedakan adjusted dan unadjusted OHLCV, terutama di sekitar stock split/dividen.
5. Jangan mengisi missing values dengan harga atau rasio buatan.
6. Sebelum menambahkan adapter baru, verifikasi dokumentasi, lisensi penggunaan, cakupan ticker IDX, kuota/rate limit, timezone, dan konsistensi corporate action.
7. Pilihan sumber hanya tersedia setelah data sumber tersebut benar-benar tersimpan; kandidat provider tidak ditampilkan seolah sudah aktif.

Perubahan ini menyediakan discovery dan dropdown pemilihan sumber di halaman Data Saham, Screener, dan Fundamental. Dropdown hanya menampilkan sumber yang sudah memiliki observasi tersimpan. Sinkronisasi OHLCV mendukung Api.co.id dan Yahoo Finance; sumber yang dipilih disimpan terpisah sehingga indikator tetap dihitung per provider.
