# Sumber berita dan status aktivasi

Konfigurasi aktif ada di config/news_sources.json. Pengguna mengonfirmasi izin penggunaan feed CNBC/CNN pada29November2026. Ini catatan konfirmasi pengguna, bukan klaim bahwa halaman ketentuan penerbit berhasil diverifikasi: halaman ketentuan CNBC/CNN menghasilkan403 pada pemeriksaan sesi ini. ANTARA tidak diaktifkan karena ketentuan membatasi berbagi untuk pribadi/nonkomersial.

| Sumber | Feed / halaman | Kegunaan | Status |
|---|---|---|---|
| CNBC Indonesia Market | https://www.cnbcindonesia.com/market/rss/ | Berita pasar, saham, reksa dana | Aktif setelah konfirmasi pengguna;100headline berhasil diambil |
| CNN Indonesia Ekonomi | https://www.cnnindonesia.com/ekonomi/rss | Bisnis, keuangan, energi, makro | Aktif setelah konfirmasi pengguna;100headline berhasil diambil |
| IDX — Pantau | https://www.idx.co.id/id/investhub/pantau | Tautan keterbukaan informasi, suspensi, notasi khusus, pemantauan khusus, dan aksi korporasi | Sumber primer untuk ditinjau; belum ada kontrak RSS/API publik yang dikonfirmasi pada implementasi ini |
| CNA Indonesia Business | https://www.cna.id/api/v1/rss-outbound-feed?_format=xml&category=3321 | Berita bisnis regional | Tidak diaktifkan untuk aplikasi bersama: halaman publisher menyebut RSS untuk penggunaan pribadi dan non-komersial |

## Aturan aktivasi

1. Jangan menganggap URL feed publik sebagai izin redistribusi.
2. Jangan mengaktifkan feed dengan ketentuan pribadi/non-komersial pada layanan multi-user.
3. Jangan melakukan scraping halaman keterbukaan informasi IDX sebelum memeriksa ketentuan akses, robots, batas request, dan hak redistribusi.
4. Simpan hanya metadata headline, publisher, URL, dan timestamp publikasi. Isi artikel tidak diunduh oleh RSS collector.
5. Feed tanpa timestamp publikasi yang dapat dipercaya dilewati agar waktu pengambilan tidak disalahartikan sebagai waktu publikasi.
6. Setiap feed dicatat dengan status provider terpisah berdasarkan hostname.

## Contoh worker

Setelah hak penggunaan dan URL dikonfirmasi, feed dapat diaktifkan secara eksplisit:

```powershell
python -m scripts.news.news_worker --interval-minutes 15 --query "Indonesia saham" --feed "https://www.cnbcindonesia.com/market/rss/" --feed "https://www.cnnindonesia.com/ekonomi/rss"
```

Contoh di atas hanya contoh konfigurasi operator; feed tidak otomatis diaktifkan oleh aplikasi.


## Windows Task Scheduler (source-only)

Worker berita 15-menit dapat didaftarkan pada akun Windows yang menjalankannya. Contoh setelah URL dan hak penggunaan dikonfirmasi:

```powershell
.\scripts\windows\register_news_worker_task.ps1 -Feed "https://www.cnbcindonesia.com/market/rss/" -Feed "https://www.cnnindonesia.com/ekonomi/rss" -StartNow
```

Untuk menghentikan dan menghapus task:

```powershell
.\scripts\windows\unregister_news_worker_task.ps1
```

Task berjalan saat pengguna Windows login, tidak sebagai Windows Service. Skrip belum dijalankan atau didaftarkan pada komputer pengguna.


## Operasi aktif29November2026

- CNBC Market dan CNN Ekonomi: masing-masing100headline,200URL unik tersimpan.
- Ulang sinkronisasi:0insert baru dari200headline valid; deduplikasi URL bekerja.
- GDELT tetap pelengkap: percobaan live gagal; pemeriksaan berikutnyaHTTP429.
- Tidak menyimpan isi lengkap, gambar atau ringkasan artikel; hanya metadata.
- Pemeriksaan repository list_articles menghasilkan20baris untuk halaman pertama.
- Belum memasang task Windows atau worker background permanen.

Satu siklus RSS memakai daftar konfigurasi aktif:

```powershell
.\.venv\Scripts\python.exe -m scripts.news.news_worker --once --skip-gdelt
```

Hilangkan --once untuk worker15menit yang dikelola operator. Hilangkan
--skip-gdelt untuk mencoba sumber pelengkap; RSS selalu dijalankan dahulu dan
kegagalan sumber lain tidak membatalkan hasil yang berhasil. --feed mengoverride
daftar konfigurasi, bukan menambah feed secara diam-diam. Status per provider
tersimpan di provider_sync yang sudah ada, tanpa tabel baru.

Acuan sumber: [CNBC RSS](https://www.cnbcindonesia.com/market/rss/),
[CNN RSS](https://www.cnnindonesia.com/ekonomi/rss),
[GDELT terms](https://www.gdeltproject.org/about.html#termsofuse),
[ANTARA terms](https://www.antaranews.com/ketentuan-penggunaan).


## Pengambilan manual dari menu

Tombol Ambil berita terbaru memanggil POST /api/v1/news/sync. Backend memeriksa
Origin, autentikasi, news.view dan role.manage, lalu mengambil RSS dari daftar
konfigurasi server. URL/nama provider tidak diterima dari request. Tidak
mengambil GDELT pada tombol ini agar kegagalan sumber pelengkap tidak menunda RSS.

Claim atomik provider_sync dengan key news.manual membatasi satu percobaan
manual tiap5menit lintas worker/user (termasuk percobaan yang gagal). Request
paralel/terlalu cepat menghasilkan429. Semua feed gagal menghasilkan503 dan
berita lama tetap utuh; kegagalan sebagian menghasilkan ringkasan200 dengan
jumlah sumber berhasil/gagal. RSS memiliki timeout dan deduplikasiURL yang sama
dengan CLI. Tidak menambah tabel, permission baru atau scheduler.

Setelah sukses, UI menginvalidasi cache halaman, mereset filter/offset dan
memuat halaman pertama. Tombol Perbarui hanya membaca data tersimpan; GET tidak
mengambil provider. Pengambilan setiap hari dapat dilakukan dengan klik tombol
ini; otomatisasi tanpa klik tetap memerlukan worker yang dijalankan operator.


## Filter relevansi pasar (042)

config/news_relevance.json versi1 memuat allowlist kata/frasa saham, emiten,
pasar modal, aksi korporasi, laporan keuangan serta makro/harga komoditas.
Batas token mencegah substring seperti sahamnya dianggap saham. Headline juga
ditolak bila mengandung frasa promosi DAN produk/aktivitas retail, bahkan jika
ada kata investor/saham. Nama retailer sendiri bukan alasan menolak: berita
akuisisi atau laba perusahaan ritel tetap bisa diterima. Semua pencocokan hanya
judul; tidak mengambil isi artikel atau menganggap keyword sebagai probabilitas.

Satu kebijakan dipakai storage RSS/GDELT dan parameter query. Migration042
menambahkan news.articles dan news.market-context ke tabel formula yang sudah
ada. Filter berada sebelum LIMIT/OFFSET sehingga artikel lama tersisih tanpa
mengosongkan halaman di tengah daftar. Cutoff source_seen_at/fetched_at pada
konteks analisis tetap berlaku. Tidak menambah tabel atau menghapus arsip.

Pemeriksaan data saat penerapan:200 tersimpan,66 relevan,134 dikecualikan;
semua7promo Transmart ditolak. Python/PostgreSQL cocok untuk200judul. Ini
heuristik konservatif, bukan klasifikasi sempurna: judul ambigu dapat terlewat.
Untuk penyesuaian, review contoh relevan/tidak relevan lalu ubah policy/version
dan regression test. Reload menu lewat Perbarui untuk membaca hasil terkini.


Tag emiten kini mengenali nama master tanpaPT/Persero/Tbk, misalnya Bank Mandiri menjadiBMRI. Batas token dipertahankan; Mandiri saja tidak dipetakan, dan tidak menebak singkatan brand. Ini tagging atas artikel yang lolos filter relevansi; bukan bukti bahwa setiap judul bernama bank layak sebagai sinyal. Method issuer_master_legal_name_v2; tidak menulis ulang data artikel.


Tagging v3 mempertahankan case untuk kode ticker; kata biasa naik tidak dipetakan keNAIK. Kode ambigu memerlukan konteks/marker eksplisit seperti saham NAIK atau (NAIK)/IDX:NAIK/$NAIK. Judul seluruhnya uppercase diperlakukan konservatif. Nama lengkap/canonical perusahaan tetap dapat dipakai tanpa mempedulikan case. Aturan ini mengurangi falsepositive, dengan konsekuensi ticker yang hanya ditulis lowercase atau kata ambigu tanpa marker bisa terlewat.
