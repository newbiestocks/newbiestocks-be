# XBRL Trailing Twelve Months Candidate Review

## Tujuan

\`scripts.xbrl.review_xbrl_ttm\` membuat kandidat TTM dari empat kandidat delta periode yang berurutan dan tidak memiliki celah tanggal. Identitas emiten, konsep, unit, dimensi, entitas, report scope, taxonomy version, dan entry point harus sama. Pengelompokan mengizinkan empat interval melewati batas tahun buku, karena TTM tidak selalu sama dengan fiscal year.

## Menjalankan

Jalankan terlebih dahulu \`scripts.xbrl.review_xbrl_interim_periods\`, kemudian:

\`\`\`powershell
.\\\\.venv\\\\Scripts\\\\python.exe .\\\-m scripts.xbrl.review_xbrl_ttm .\\\\data\\\\interim-period-review.json --output .\\\\data\\\\ttm-review.json
\`\`\`

## Aturan kandidat

- Harus ada empat interval durasi yang tepat berurutan; awal interval berikutnya adalah satu hari setelah akhir interval sebelumnya.
- Identitas emiten, konsep QName, unit, dimensi, entitas, report scope, taxonomy version, dan entry point harus konsisten.
- Total rentang harus 330–400 hari sebagai guard screening yang luas, bukan bukti final periode 12 bulan.
- Waktu ketersediaan kandidat adalah waktu publikasi paling akhir dari seluruh sumber.
- Kandidat mempertahankan empat delta dan referensi filing sumber.
- Batas tahun buku boleh dilintasi, sehingga empat periode tidak diwajibkan memiliki fiscal-year start yang sama.

## Batasan

Hasil adalah kandidat review, bukan TTM final. Tool tidak mengesahkan restatement, comparative columns, accounting policy changes, XBRL accuracy interval, atau kesetaraan akuntansi. Tool hanya menerima delta durasi dari tahap sebelumnya; fakta instant/balance sheet tidak dihitung. Tidak ada penyimpanan database, fundamental mapping, maupun sinyal BUY/HOLD/SELL. Semua output \`runtime_eligible=false\`.
