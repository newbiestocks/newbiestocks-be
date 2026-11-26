# Katalog kandidat sumber berita

Dokumen ini adalah daftar kandidat, bukan daftar feed yang otomatis diaktifkan. Worker berita menerima feed melalui argumen `--feed`; aktivasi dilakukan setelah URL, stabilitas, hak penggunaan, dan cakupan kontennya ditinjau.

| Sumber | Feed / halaman | Kegunaan | Status |
|---|---|---|---|
| CNBC Indonesia Market | https://www.cnbcindonesia.com/market/rss/ | Berita pasar, saham, reksa dana | Kandidat RSS; ketentuan penggunaan/redistribusi perlu ditinjau |
| CNN Indonesia Ekonomi | https://www.cnnindonesia.com/ekonomi/rss | Bisnis, keuangan, energi, makro | Kandidat RSS; ketentuan penggunaan/redistribusi perlu ditinjau |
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
