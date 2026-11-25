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
