# Preferensi sumber data

Pengaturan sumber disimpan per akun pada tabel `user_source_preference`, terpisah dari pengaturan tema `user_setting`. Pengguna dapat memilih sumber default untuk harga/teknikal dan fundamental melalui halaman **Sumber Data**.

API:
- `GET /api/v1/settings` mengembalikan `theme`, `price_source`, dan `fundamental_source`.
- `PUT /api/v1/settings` menerima satu atau beberapa field: `theme`, `price_source`, `fundamental_source`. Nilai sumber `null` menghapus default.
- Setiap sumber non-null harus sudah memiliki observasi pada tabel data terkait. Backend memvalidasi sumber terhadap daftar sumber yang tersedia dan mengikat pengaturan ke akun dari sesi aktif, bukan user ID dari browser.
- Preferensi sumber hanya menentukan pilihan awal di UI; pengguna tetap dapat mengganti filter per halaman. Data dan indikator dari provider berbeda tidak digabung.

Migrasi `022_source_preferences` bergantung pada `021_market_screener`, yang bergantung pada `020_portfolio_reversal`. Jalankan migrasi setelah memeriksa revision database dan membuat backup. Tidak ada migrasi yang dijalankan oleh perubahan kode ini.
