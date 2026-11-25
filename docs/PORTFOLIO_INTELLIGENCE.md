# Portfolio Intelligence (Snapshot Analytics)

## Endpoint

`GET /api/v1/portfolios/{portfolio_id}/analytics?source=api.co.id`

Memerlukan sesi aktif, permission `portfolio.view`, dan permission `market.view`. Hanya membaca portofolio milik sesi aktif dan memakai satu sumber harga yang dipilih; tidak mencampur sumber.

## Metrik

- Saldo kas, opening cash, setoran, penarikan, dan modal bersih.
- Posisi terbuka, kuantitas, cost basis, harga penutupan terakhir, market value, unrealized P/L dan return per posisi.
- Realized P/L dari transaksi SELL yang masih efektif.
- Total P/L = equity - modal bersih, serta return terhadap modal bersih.
- Fee transaksi aktif.
- Konsentrasi: bobot kas, top-5 position weight, HHI, dan effective number of positions.

Baris transaksi/mutasi yang telah dibatalkan melalui reversal tidak dihitung sebagai aktivitas aktif. Harga yang tidak tersedia tidak diisi dengan nol. Jika ada posisi tanpa harga pada sumber terpilih, total equity/P&L/return dan bobot konsentrasi dinyatakan null karena valuasi tidak lengkap.

## Definisi dan batasan

- Return merupakan snapshot sederhana terhadap `opening_cash + deposits - withdrawals`, bukan time-weighted return atau money-weighted IRR.
- Realized P/L dan unrealized P/L mengikuti ledger biaya yang ada; fee pembelian melekat pada cost basis, fee penjualan mengurangi realized P/L.
- HHI hanya mengukur konsentrasi nilai posisi; tidak mengukur korelasi, volatilitas portofolio, atau risiko fundamental.
- Sector allocation belum dihitung karena ledger belum terhubung dengan klasifikasi sektor issuer yang disetujui.
- Dividen belum tersedia sebagai jenis transaksi khusus.
- Historical performance, drawdown, dan time-weighted return belum dihitung karena belum ada snapshot equity portofolio historis.
- Harga adalah data historis dari source terpilih, bukan harga realtime. Corporate action dan perubahan jumlah saham belum direkonstruksi otomatis.

Tidak ada migration baru, data dummy, test, lint, atau build.

## Historical performance endpoint

`GET /api/v1/portfolios/{portfolio_id}/performance?source=api.co.id&limit=250`

Endpoint ini merekonstruksi nilai portofolio per sesi dari ledger transaksi/setoran/penarikan dan harga penutupan harian dari satu source. Default output 250 sesi; query limit maksimum 500. Perhitungan membaca maksimal 500 candle terbaru per simbol dan membatasi ledger gabungan hingga 100.000 baris serta 100 simbol.

- Replay BUY/SELL dan reversal menggunakan biaya transaksi serta realized P/L ledger.
- Setoran/penarikan dan reversal-nya diperlakukan sebagai external cash flow untuk perhitungan TWR.
- Menghasilkan equity, cash, market value, daily return, cumulative time-weighted return, annualized volatility, dan maximum drawdown.
- Tanggal ledger dikonversi ke kalender sesi `Asia/Jakarta`.

TWR, volatilitas, dan drawdown hanya diterbitkan jika seluruh sesi yang direkonstruksi memiliki harga untuk semua posisi yang sedang dipegang. Jika ada harga hilang, sesi ditandai incomplete dan metrik agregat tersebut menjadi null. Tidak ada forward-fill atau harga nol.

**Catatan rekonstruksi:** transaksi hanya memiliki waktu pencatatan, bukan timestamp eksekusi broker. Karena itu event dipetakan ke tanggal kalender IDX dan intraday timing relatif terhadap waktu penutupan tidak diketahui. Hasil adalah rekonstruksi review, bukan laporan broker atau NAV resmi. Corporate action, dividen, ticker berubah, dan delisting belum direkonstruksi. Harga dibatasi 500 sesi per simbol.

## Historical risk exposure

`GET /api/v1/portfolios/{portfolio_id}/risk?source=api.co.id&lookback=250`

Mengukur risiko historis posisi saham terbuka menggunakan bobot nilai pasar posisi saat ini dan return harian close-to-close yang memiliki tanggal sama.

- Bobot posisi berdasarkan market value terbaru dari source terpilih; bobot dinormalisasi hanya terhadap total saham, kas dikecualikan.
- Historical VaR 95% dan 99%, expected shortfall 95%, dan annualized volatility.
- Pairwise correlation antarposisi dari observasi tanggal yang sama.
- Minimal 60 observasi return bersama diperlukan untuk metrik agregat.
- Jika harga terakhir untuk salah satu posisi tidak tersedia, metrik risiko tidak dihitung.
- Maksimum 100 posisi; lookback 60–500 sesi.

Ini merupakan *current-weight historical shock analysis*, bukan simulasi portofolio historis dengan bobot yang berubah dari waktu ke waktu. Close harga tidak disesuaikan otomatis untuk corporate action/dividen. Tidak ada sektor/faktor yang ditebak, dan risiko kas tidak dimodelkan.
