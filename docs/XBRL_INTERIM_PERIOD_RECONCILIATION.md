# XBRL Interim Period Reconciliation Review

## Tujuan

`scripts.xbrl.review_xbrl_interim_periods` mengidentifikasi fakta durasi kumulatif (YTD) dan membuat kandidat selisih antara dua tanggal akhir kumulatif. Contohnya, nilai YTD Juni dikurangi YTD Maret dapat menjadi kandidat nilai April–Juni. Hasil tidak pernah otomatis dianggap sebagai angka kuartal yang sah.

## Manifest tambahan

Manifest dari `scripts.xbrl.review_xbrl_filing_scope` perlu menambahkan dua field untuk setiap filing:

- `fiscal_year_start`: awal tahun buku emiten yang diverifikasi dari sumber.
- `period_basis`: `ytd`, `quarter`, `annual`, atau `unknown`.

Contoh struktur (placeholder, bukan data emiten):

```json
{
  "filings": [
    {
      "file_sha256": "<SHA-256 dokumen XBRL asli>",
      "filing_type": "interim",
      "period_start": "YYYY-MM-DD",
      "period_end": "YYYY-MM-DD",
      "fiscal_year_start": "YYYY-MM-DD",
      "period_basis": "ytd",
      "audit_status": "reviewed",
      "restatement_status": "original",
      "evidence_ref": "<referensi sumber resmi>"
    }
  ]
}
```

Metadata manifest harus tetap dipasangkan dengan hash dokumen asli, bukan hash file JSON hasil parser.

## Menjalankan

```powershell
.\\.venv\\Scripts\\python.exe .\-m scripts.xbrl.review_xbrl_interim_periods .\\data\\parsed .\\data\\filing-manifest.json --output .\\data\\interim-period-review.json
```

## Cara kerja

- Fakta instant tidak dipakai untuk rekonsiliasi durasi.
- Context duration yang dimulai tepat pada `fiscal_year_start` dikategorikan sebagai kandidat kumulatif YTD/annual.
- Context duration lain ditampilkan terpisah; tidak otomatis diasumsikan quarter-only.
- Kandidat delta dibuat untuk fakta dengan emiten, report scope, taxonomy version, entry point, konsep, unit, dimensi, entitas, dan fiscal-year start yang sama.
- Periode hasil adalah hari setelah akhir periode kumulatif sebelumnya sampai akhir periode kumulatif berikutnya.
- Waktu publikasi kedua filing dipertahankan. `candidate_available_at` adalah waktu paling akhir dari kedua sumber, sehingga delta tidak boleh dipakai sebelum kedua laporan tersedia.
- Bila laporan sebelumnya dipublikasikan setelah laporan berikutnya, kandidat ditandai `uses_later_published_prior_filing=true`; hal ini dapat terjadi karena restatement dan membutuhkan review.

## Batasan penting

Kandidat delta **bukan** otomatis nilai kuartal. Dua tanggal kumulatif berurutan tidak membuktikan bahwa selisihnya merupakan kuartal fiskal standar. Tool tidak menyelesaikan comparative columns, restatement supersession, perubahan kebijakan akuntansi, konversi unit/mata uang, accuracy interval XBRL, atau TTM. Semua hasil `runtime_eligible=false`; tidak ada data yang ditulis ke `stock_fundamental` atau database lain.


## Tahap kandidat TTM

Output delta periode dapat diteruskan ke [XBRL_TTM_REVIEW.md](XBRL_TTM_REVIEW.md) untuk menyusun kandidat TTM dari empat interval berurutan. Kandidat dapat melintasi batas tahun buku dan tetap membawa waktu ketersediaan sumber. Ini bukan metrik final atau sinyal transaksi.
