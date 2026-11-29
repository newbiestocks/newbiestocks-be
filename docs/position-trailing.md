# Trailing posisi simulasi dan portofolio

Trailing adalah informasi perencanaan; ia tidak mengirim order atau mengeksekusi
stop. Stop manual paper dan perhitungan `risk_at_stop` tidak diubah otomatis.
Nilai dapat terlampaui saat gap, dan bukan jaminan harga eksekusi.

Untuk posisi aktif, pengguna yang memiliki `market.view` dan izin mengelola
posisi dapat POST `/{account_id}/positions/{symbol}/trailing` di bawah prefix
`/api/v1/paper/accounts` atau `/api/v1/portfolios`. Body:
`{"source":"bei.public.eod","peak_price":"125"}`. Source default BEI bila
tidak disertakan; source lama eksplisit tetap kompatibel. Request harus
memenuhi pemeriksaan origin dan autentikasi yang sama dengan mutasi lainnya.
GET pada path yang sama mengembalikan state dan maksimal 100 riwayat terbaru;
memerlukan izin membaca akun terkait. Semua akses dibatasi pemilik akun.

Perhitungan memakai biaya perolehan per saham sebagai entry, 15 candle terakhir
satu sumber, dan peak tertinggi dari input, entry dan state sebelumnya. ATR
adalah rata-rata 14 true range. Stop baru adalah maksimum stop sebelumnya,
stop awal ATR dan trailing yang sudah aktif. Nilai stop lama dibulatkan ke
atas jika fraksi baru lebih besar agar tidak turun. Account row dikunci dalam
transaksi, sehingga penutupan dan pembaruan posisi tidak berjalan bersamaan.
Histori append-only memuat cycle ID, peak, ATR, stop, sumber, tanggal dan
fraksi. Saat posisi tertutup, update ditolak. Ketika jumlah bergerak dari nol
ke positif, state lama direset dan perhitungan berikutnya membuat cycle ID baru;
histori lama tetap ada. Pembatalan transaksi portofolio yang membuka posisi dari
nol juga memulai siklus baru.

Fraksi dihitung dari close terakhir yang tersimpan, sebagai perkiraan harga
previous untuk sesi berikutnya. BEI menetapkan fraksi menurut previous selama
satu hari bursa; data lama atau aksi korporasi dapat membuat perkiraan ini
tidak sesuai dengan previous sesi aktual. Stop dan target dibulatkan ke bawah,
aktivasi ke atas; harga pasar, keterlaksanaan dan auto-rejection tidak dijamin.
Lihat [mekanisme perdagangan BEI](https://www.idx.co.id/id/produk/mekanisme-dan-jam-perdagangan/).
BEI dibaca melalui query bersama `bei_price_history`, tanpa menyalin harga ke
`market_close`. ATR memerlukan high, low dan close asli minimal 15 observasi;
open tidak diperlukan. Jika data yang dibutuhkan tidak tersedia/tidak valid,
endpoint menolak perhitungan tanpa harga sintetis atau mencampur sumber.

Form memilih posisi aktif pertama, memakai sumber BEI otomatis dan menyebut
peak sebagai "Harga tertinggi sejak beli". Respons dari akun sebelumnya diabaikan
dan submit ganda dicegah. Perhitungan tetap advisory dan tidak mengubah stop
manual maupun risk_at_stop pada ledger paper.

Migration 032 dan 033 bersifat additive; backup sebelum penerapan dan uji pada
database test terpisah tetap diperlukan. Downgrade akan menghapus state dan
histori trailing baru; jangan jalankan downgrade pada data yang ingin disimpan.
