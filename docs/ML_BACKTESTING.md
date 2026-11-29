# ML & Backtesting Research

## Backtest API

- `POST /api/v1/backtests` menjalankan simulasi milik pengguna yang memiliki permission `backtest.run`.
- `GET /api/v1/backtests` dan `GET /api/v1/backtests/{run_id}` hanya menampilkan hasil milik pengguna aktif.
- Versi strategi: `sma_5_20_point_in_time_v3`, `ema_9_21_point_in_time_v1`, dan `rsi_14_reversion_point_in_time_v1`.
- Data harga dibaca dari satu simbol dan satu source; tidak mencampur provider.
- Input periode maksimum 730 hari dan data dibatasi 1.000 baris per simulasi.
- Hasil menyertakan hash dataset, waktu sumber, waktu fetch, equity curve, trade ledger, dan asumsi.

### Metrik

Return total, CAGR, annualized volatility, Sharpe dengan risk-free rate nol, maximum drawdown, buy-and-hold benchmark, jumlah trade selesai, win rate, profit factor, average realized P/L, dan exposure.

Benchmark buy-and-hold memakai asumsi biaya masuk dan tidak memasukkan biaya likuidasi akhir. Hasil strategi mark-to-market pada close terakhir; posisi terbuka tetap dicatat sebagai posisi terbuka.

### Batasan simulasi

- Sinyal strategi terpilih memakai data yang tersedia sebelum sesi eksekusi; fill menggunakan close hari eksekusi dengan slippage hipotetis.
- Stop diperiksa dari close yang telah diketahui sebelumnya dan dieksekusi pada close sesi berikutnya; gap dapat memperbesar kerugian.
- Tidak ada order book, antrean, partial fill, market impact, pajak, corporate action, dividen, atau rekonstruksi ticker berubah/delisting.
- Benchmark dan strategi bukan proyeksi atau jaminan hasil masa depan.
- Tidak mengoptimalkan parameter di data yang sama dan tidak mengklaim hasil out-of-sample universal.

## Logistic baseline model

Training CLI:

```powershell
.\.venv\Scripts\python.exe -m scripts.research.train_model --symbol BBCA --source api.co.id --version logistic-bbca-v2
```

Perintah hanya contoh pemanggilan; training tidak dijalankan dalam perubahan ini. Gunakan hanya jika dataset lokal memiliki observasi point-in-time yang cukup.

Model menggunakan fitur close-only:
- return 5 observasi
- return 20 observasi
- rasio SMA5 terhadap SMA20

Label adalah arah close setelah lima observasi. Sampel hanya masuk jika label sudah matang pada training cutoff dan data sumber/fetched tersedia pada waktu keputusan.

Evaluasi:
- Holdout berdasarkan urutan waktu 80/20 dengan purge label horizon di batas train/test.
- Expanding-window walk-forward tiga fold, dengan purge label yang menyeberangi awal test fold.
- Accuracy, precision/recall positif, Brier score belum terkalibrasi, confusion matrix, dan majority-class baseline.
- Scaling fitur dipelajari hanya dari training fold.
- Model tetap status `research`; probabilitas belum dikalibrasi dan bukan prediksi yang diaktifkan.

Minimal 100 sampel point-in-time dibutuhkan untuk training; tiap fold walk-forward memerlukan sekurang-kurangnya 60 sampel train dan 20 sampel test serta dua kelas label. Fold yang tidak memenuhi syarat ditandai skipped, bukan dipaksakan.

## Operasional dan tata kelola

- Training dijalankan sebagai CLI di luar request web.
- Artifact dan evaluation disimpan pada model registry yang sudah ada, dengan dataset hash dan artifact hash.
- Backtest menyimpan request hash untuk idempotensi dan dataset hash untuk provenance.
- Tidak ada order broker, paper/live execution, auto-activation model, atau rekomendasi BUY/HOLD/SELL.
- Hasil tidak diverifikasi runtime pada perubahan ini. Tidak menjalankan test, lint, build, training, backtest, atau migration.

## Model preview (research only)

`GET /api/v1/models/{model_id}/preview?as_of=...`

- Hanya model berstatus `research`, jenis logistic baseline, dan feature version yang cocok.
- Waktu acuan wajib timezone-aware, tidak boleh di masa depan, dan tidak boleh mendahului training cutoff model.
- Data harga disaring berdasarkan `source_timestamp` dan `fetched_at` yang sudah tersedia pada `as_of`.
- Memerlukan 21 candle dan harga terakhir tidak boleh lebih tua dari 10 hari kalender.
- Artifact SHA-256 diverifikasi sebelum inferensi.
- Output hanya probabilitas arah lima observasi yang belum dikalibrasi dan fitur yang dipakai; tidak mengeluarkan BUY/HOLD/SELL, confidence, atau order.
- Model dengan feature version lama ditolak, bukan dipaksa kompatibel.

## Strategy set

Backtest kini menyediakan tiga strategi long/cash yang memakai data point-in-time dan asumsi fill/stop yang sama:

- `sma_5_20`: entry saat SMA5 menembus ke atas SMA20; exit saat SMA5 turun ke bawah SMA20 atau stop.
- `ema_9_21`: entry saat EMA9 menembus ke atas EMA21; exit saat EMA9 turun ke bawah EMA21 atau stop. EMA diinisialisasi dengan SMA awal.
- `rsi_14_reversion`: entry saat RSI Wilder 14 menembus naik melewati 30; exit saat RSI mencapai 55 atau stop.

Strategi dipilih pada field `strategy` di request backtest. Versi strategi dicatat di hasil. Tidak ada short, leverage, pyramiding, atau optimasi parameter. Threshold RSI adalah parameter strategi yang transparan, bukan klaim optimal.

## Ketersediaan data Registry Model

GET /api/v1/models/readiness (model.manage) menyajikan inventaris data BEI, IHSGYahoo, sahamdijalurtraininglama, berita, kalender, fundamental danmodel. Threshold125sesi adalahbataspemeriksaanawaldaritrainer saatini; counttanggal distinct bukanjumlahsampelPITvalid danbukanbuktikelayakanmodel. Flagbei/news/calendar_training_connected menjelaskan inputtrainer yangsaatinimasihclose-onlymarket_close. TidakmenyalindataBEIataumengubahtraining.

UI menggantiparagrafoperator/metricdanpesanbelumadamodellama dengantabelkebutuhandata. Fundamental tidakdijadikanblocker modelteknikal; berita/kalender adalahpelengkapsentimen/konteks yangbelummenjadifiturtrainer. Detailmodel/evaluasiyangsudahadamasihditampilkan.
