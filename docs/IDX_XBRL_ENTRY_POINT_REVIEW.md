# IDX XBRL Entry Point & Issuer Scope Review

## Dasar resmi dan pemisahan klasifikasi

IDX menerbitkan Taxonomy 2020 dengan delapan entry point pelaporan: general industry, property industry, infrastructure industry, financial and sharia industry, securities industry, insurance industry, collective investment contract, dan financing industry. IDX juga menerbitkan daftar perusahaan tercatat berdasarkan entry point. Rujukan resmi:
- https://www.idx.id/id/perusahaan-tercatat/xbrl/
- IDX Taxonomy 2020 Guidebook dan dokumen pendukung tersedia pada halaman tersebut.

Entry point adalah cakupan/pola penyajian laporan XBRL. Ia **bukan** kode sektor IDX-IC dan tidak boleh disamakan otomatis dengan klasifikasi sektor emiten. Satu entry point dapat mencakup beberapa sektor/subsektor. Karena itu pipeline menyimpan keduanya sebagai konsep terpisah.

## CSV input

Tool menerima file CSV lokal dengan kolom wajib:
- `symbol`
- `entry_point`
- `effective_from` (YYYY-MM-DD)
- `source_url` (HTTPS)
- `available_at` (ISO-8601 dengan timezone)
- `evidence_ref` (referensi halaman/baris/dokumen sumber)

Kolom opsional: `effective_to` (YYYY-MM-DD). Nilai entry_point harus salah satu dari delapan kode yang didukung tool. Tidak ada daftar emiten atau assignment contoh yang disertakan.

## Menjalankan review

```powershell
.\\.venv\\Scripts\\python.exe .\-m scripts.xbrl.review_idx_entry_points .\\data\\issuer-entry-points.csv --output .\\data\\issuer-entry-point-review.json
```

Path file di atas hanya lokasi input lokal yang harus diisi dari daftar resmi IDX yang diperoleh pengguna secara sah.

## Kebijakan

- Semua assignment hasil parsing tetap `needs_review` dan `runtime_eligible=false`.
- Tidak menebak entry point dari nama/ticker atau sektor IDX-IC.
- Simpan tanggal efektif dan provenance untuk menghindari penggunaan klasifikasi terkini pada filing historis.
- Konflik assignment untuk emiten dan tanggal efektif yang sama ditandai.
- Baru setelah verifikasi independen, registry mapping konsep dapat diikat ke entry point dan versi taxonomy yang tepat.

Tool memvalidasi struktur dan metadata provenance saja. Ia tidak mengautentikasi isi sumber, tidak memverifikasi daftar emiten resmi, dan tidak menyimpulkan sektor emiten.

Tidak ada data dummy, koneksi database, request jaringan, test/lint/build, atau migrasi.
