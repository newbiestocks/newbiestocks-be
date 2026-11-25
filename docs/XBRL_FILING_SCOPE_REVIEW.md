# XBRL Filing Period and Report Scope Review

## Tujuan

`scripts.xbrl.review_xbrl_filing_scope` menggabungkan metadata dari hasil `scripts.xbrl.parse_xbrl` dengan manifest metadata filing yang diverifikasi operator. Tujuannya menjaga agar fakta dari laporan tahunan/interim, konsolidasian/tersendiri, audited/unaudited, dan original/restated tidak tercampur tanpa review.

Tool ini tidak memilih filing paling benar secara otomatis dan tidak menyatakan manifest telah terautentikasi.

## Manifest

Buat JSON lokal dengan bentuk berikut. Ini adalah struktur kosong/placeholder, bukan data emiten:

```json
{
  "filings": [
    {
      "file_sha256": "<SHA-256 dari dokumen XBRL asli>",
      "filing_type": "annual | interim | quarterly | semiannual | other",
      "period_start": "YYYY-MM-DD",
      "period_end": "YYYY-MM-DD",
      "audit_status": "audited | reviewed | unaudited | unknown",
      "restatement_status": "original | restated | unknown",
      "restates_filing_ref": "<wajib jika restated>",
      "evidence_ref": "<referensi dokumen/halaman sumber>",
      "consolidation_scope_evidence": "<bukti konsolidasian jika scope consolidated>",
      "standalone_scope_evidence": "<bukti tersendiri jika scope standalone>",
      "issuer_classification_source": "<sumber klasifikasi emiten jika dicatat>",
      "issuer_classification_effective_from": "YYYY-MM-DD"
    }
  ]
}
```

Satu record manifest dipasangkan berdasarkan SHA-256 file asli yang tercatat dalam `document.sha256` output parser. Jangan menggunakan hash JSON hasil parser. `evidence_ref` perlu mengarah ke bukti yang benar-benar diperiksa. Nilai placeholder tidak boleh dipakai sebagai bukti.

## Menjalankan

```powershell
.\\.venv\\Scripts\\python.exe .\-m scripts.xbrl.review_xbrl_filing_scope .\\data\\parsed .\\data\\filing-manifest.json --output .\\data\\filing-scope-review.json
```

Direktori input berisi JSON hasil `scripts.xbrl.parse_xbrl`. Manifest hanya metadata lokal yang diisi berdasarkan dokumen sumber resmi. Dokumen hasil parser juga wajib memiliki `symbol`, `filing_ref`, `taxonomy_version`, `entry_point`, dan report scope yang eksplisit; isi `filing_ref` dengan ID/nomor filing resmi ketika menjalankan parser.

## Prinsip komparabilitas

Filing hanya dikelompokkan sebagai kandidat perbandingan jika sama pada:
- emiten
- awal dan akhir periode
- report scope (consolidated/standalone)
- versi taxonomy
- entry point

Filing annual/interim, audited/unaudited, original/restated tetap ditampilkan sebagai metadata; tool tidak menganggap satu kategori selalu lebih baik atau otomatis memilih filing terbaru. Restatement harus menyebut filing yang digantikan. Untuk annual/interim, angka YTD dan quarter standalone tidak boleh dicampur tanpa proses rekonsiliasi periode yang eksplisit.

## Status dan batasan

- Metadata tidak lengkap atau tidak konsisten: `blocked`.
- Metadata struktural lengkap: `needs_review`, bukan approved.
- Seluruh output selalu `runtime_eligible=false`.
- Tool tidak mengautentikasi source URL/evidence, tidak memutuskan filing yang sah, tidak menghitung TTM, tidak menggabungkan comparative columns, dan tidak menulis database.
- Context period diringkas untuk inspeksi; validasi lengkap terhadap aturan filing belum dilakukan.

Tidak ada filing contoh, dummy data, database, test/lint/build, atau migrasi yang disertakan.


## Rekonsiliasi YTD dan periode interim

Setelah filing scope direview, tambahkan `fiscal_year_start` dan `period_basis` pada manifest untuk menjalankan [XBRL_INTERIM_PERIOD_RECONCILIATION.md](XBRL_INTERIM_PERIOD_RECONCILIATION.md). Tool membedakan context duration yang dimulai pada awal tahun buku dari durasi lainnya, lalu membuat kandidat selisih kumulatif. Nilai hasil bukan otomatis nilai kuartal; waktu publikasi kedua sumber tetap dibawa untuk menjaga analisis as-of.
