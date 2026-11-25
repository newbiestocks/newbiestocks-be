# Perbandingan sumber harga historis

Endpoint `GET /api/v1/stocks/{symbol}/prices/compare` membandingkan `close_price` dari dua sumber pada tanggal pasar yang sama. Parameter wajib `source_a` dan `source_b`; parameter `start`, `end`, dan `limit` opsional (maksimum 500 baris terbaru). Endpoint memerlukan sesi dan permission `market.view`.

Ringkasan jumlah sesi cocok dan sesi yang hanya tersedia di salah satu sumber dihitung untuk seluruh rentang. Tabel perbandingan menampilkan paling banyak `limit` tanggal terbaru. Selisih persentase menggunakan `abs(A-B) / ((abs(A)+abs(B))/2) * 100`; tanggal yang hilang tidak diisi nol.

Endpoint hanya membaca database dan tidak memanggil provider. Selisih bukan penilaian otomatis atas kebenaran provider. Basis penyesuaian corporate action, mata uang, waktu publikasi, dan metodologi bisa berbeda atau belum diketahui. Jangan merata-ratakan harga antar-provider. Hasil hanya alat pemeriksaan provenance dan konsistensi, bukan sinyal transaksi.
