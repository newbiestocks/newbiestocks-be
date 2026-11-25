# Fundamental Scoring

## Tujuan dan batasan

Endpoint `GET /api/v1/stocks/{symbol}/fundamentals/score` menghitung skor heuristik 0–100 dari metrik fundamental yang telah diimpor dan tersedia pada waktu acuan. Skor dihitung **terpisah untuk setiap sumber dan satu periode fiskal terbaru**; data dari dua penerbit atau periode laporan berbeda tidak digabung. Jika metrik pada periode terbaru belum cukup, sistem tidak mengambil rasio dari periode lama untuk melengkapi skor. Observasi tetap tunduk pada filter point-in-time `available_at` dan `fetched_at`.

Scoring tidak membuat nilai fundamental baru. Metrik yang tidak tersedia, memiliki angka tidak valid, atau unit yang tidak dikenali tidak diberi skor. Skor baru diterbitkan jika minimal dua dari empat kategori tersedia; status `partial` menunjukkan hanya dua kategori tersedia. Kurang dari dua kategori menghasilkan `insufficient_data` dan `score: null`.

## Kategori dan bobot

| Kategori | Bobot | Metrik sumber | Skala heuristik |
|---|---:|---|---|
| Profitabilitas | 30 | ROE (%) | <=0: 0; 0–5: 8; 5–10: 16; 10–15: 24; >=15: 30 |
| Pertumbuhan | 25 | Revenue growth dan/atau earnings growth (%) | <0: 0; 0–5: 8; 5–10: 16; 10–20: 20; >=20: 25 |
| Solvabilitas | 20 | DER (x/kali) | <=0,5: 20; <=1: 16; <=2: 10; >2: 4 |
| Valuasi | 25 | PER dan/atau PBV (x/kali) | PER: <=10: 13; <=15: 10; <=25: 7; >25: 4. PBV: <=1: 12; <=2: 9; <=4: 6; >4: 3 |

Unit yang dikenali untuk ROE/growth adalah `%`, `percent`, `persen`, atau `pct`; unit untuk DER/PER/PBV adalah `x`, `kali`, `times`, atau `multiple`. Nilai disimpan dan dibaca sesuai angka yang dilaporkan sumber (misalnya 15 dengan unit `%`, bukan 0,15 kecuali sumber memang melaporkannya demikian). Unit lain tidak dinilai. Jika dua metrik tersedia dalam kategori yang sama, kategori pertumbuhan memakai rata-rata metrik pertumbuhan yang tersedia; kategori valuasi menormalkan poin rasio yang tersedia terhadap bobot kategori 25. Skor akhir dinormalisasi terhadap bobot kategori yang tersedia, bukan bobot kategori yang hilang.

## Interpretasi dan kehati-hatian

- >=75: fundamental relatif kuat menurut heuristik.
- 50–74,99: fundamental campuran menurut heuristik.
- <50: fundamental perlu ditinjau menurut heuristik.

Batas tersebut adalah parameter awal aplikasi, bukan standar BEI. Belum ada penyesuaian sektor, pembandingan peer, analisis tren multi-tahun, kualitas laba, arus kas, corporate action, atau penyesuaian akuntansi. DER sangat berbeda maknanya antarindustri, terutama pada perbankan dan lembaga keuangan. PER/PBV hanya dinilai dari rasio yang benar-benar dilaporkan sumber; aplikasi tidak menghitungnya dari harga tanpa data EPS, ekuitas, dan jumlah saham yang valid.

Skor bukan prediksi, sinyal BUY/HOLD/SELL, atau rekomendasi investasi. Data dan sumber wajib diverifikasi pengguna.
