# IDX XBRL Sector Account Mapping Registry

## Tujuan

Tahap ini menyiapkan format registry dan pemeriksa struktur untuk pemetaan konsep taxonomy XBRL ke metrik fundamental berdasarkan sektor emiten. Tidak ada mapping konsep IDX yang dikarang atau diaktifkan. Registry baru boleh diisi setelah paket taxonomy dan filing resmi yang relevan diperiksa.

## Format registry

Registry JSON menggunakan struktur berikut (kerangka kosong, bukan data perusahaan atau mapping contoh):

```json
{
  "schema_version": 1,
  "taxonomy_version": "versi taxonomy yang diverifikasi",
  "entry_point": "entry point taxonomy yang diverifikasi",
  "taxonomy_fingerprint": "SHA-256 dari katalog konsep",
  "mappings": []
}
```

Setiap mapping yang ditambahkan harus mencantumkan:
- `concept_qname`: QName taxonomy yang persis ada di katalog.
- `sector_code`: kode sektor dari klasifikasi emiten yang punya sumber dan tanggal efektif.
- `fundamental_metric`: kode metrik internal yang terdefinisi.
- `period_type`: `instant`, `duration`, `either`, atau `unknown`.
- `unit_policy` dan `dimensions_policy`: aturan eksplisit, bukan tebakan.
- `review_status`: `draft`, `needs_review`, `approved`, atau `rejected`.
- Mapping `approved` wajib memiliki evidence, reviewer, timestamp review, periode, unit policy, dan dimensions policy.

## Pemeriksaan lokal

Setelah memperoleh taxonomy package secara sah dan menjalankan katalog:

```powershell
.\\.venv\\Scripts\\python.exe .\-m scripts.xbrl.catalog_xbrl_taxonomy .\\data\\taxonomy.zip --output .\\data\\taxonomy-catalog.json
.\\.venv\\Scripts\\python.exe .\-m scripts.xbrl.validate_xbrl_mapping_registry .\\data\\mapping-registry.json .\\data\\taxonomy-catalog.json --output .\\data\\mapping-review.json
```

Nama file adalah lokasi lokal pengguna; tidak ada fixture atau data dummy disertakan. Fingerprint katalog mengikat registry pada himpunan konsep/schema metadata tertentu. Perubahan taxonomy atau entry point harus memicu review ulang.

## Prinsip akuntansi dan sektor

- Jangan menyamakan akun hanya karena labelnya mirip. Periksa definisi konsep, type, periodType, balance, calculation/presentation context, dimensions, report scope, dan disclosure.
- Mapping bank, asuransi, multifinance, pertambangan, manufaktur, dan sektor lain harus dipisahkan jika substansi akuntansinya berbeda.
- Jangan melakukan agregasi beberapa konsep ke satu metrik tanpa aturan agregasi yang terdokumentasi dan disetujui.
- Jangan mengonversi unit, skala, tanda, mata uang, atau periode secara otomatis.
- Mapping yang belum disetujui tidak boleh dipakai runtime. Mapping yang disetujui tetap harus cocok dengan taxonomy version, entry point, sektor, periode, unit, dan dimensi filing.

## Batasan

Validator hanya memeriksa struktur registry, keberadaan QName, metadata periodType/balance sederhana, fingerprint, dan kelengkapan review. Ia bukan penentu kesetaraan akuntansi, bukan validasi sektor, dan belum mengintegrasikan mapping ke `stock_fundamental` atau scoring. Belum ada paket IDX resmi maupun filing nyata yang dikonfirmasi oleh tahap ini.

Tidak ada migration, database write, jaringan, dummy data, test/lint/build, atau sinyal BUY/HOLD/SELL.


## Kamus semantik metrik

Sebelum memilih konsep taxonomy, gunakan kamus kanonis `config/fundamental_metric_dictionary.json`. Kamus ini menyamakan definisi internal kode metrik yang diterima importer, bukan mengklaim bahwa konsep IDX tertentu setara dengan metrik tersebut.

Validasi tambahan:

```powershell
.\\.venv\\Scripts\\python.exe .\-m scripts.xbrl.validate_fundamental_metric_dictionary .\\data\\mapping-registry.json .\\config\\fundamental_metric_dictionary.json --output .\\data\\metric-semantic-review.json
```

PER, PBV, ROE, DER, revenue growth, dan earnings growth merupakan metrik turunan; jangan memetakan satu konsep XBRL mentah langsung ke metrik tersebut. `dividend` masih diblokir sampai definisinya diperjelas. Metrik dengan ruang lingkup atau atribusi yang belum ditentukan juga diblokir. Hasil validator tidak pernah mengaktifkan mapping.


## Sector accounting review policy

Gunakan `config/xbrl_sector_accounting_review_policy.json` sebagai checklist saat meninjau kesetaraan akun. Profil banking, insurance, securities, financing, dan non-financial hanya mengarahkan hal yang perlu diperiksa; profil tersebut bukan kode IDX-IC dan tidak boleh ditetapkan berdasarkan ticker atau entry point XBRL.

Untuk mapping berstatus `approved`, validator kini membutuhkan sumber klasifikasi emiten dan tanggal efektif, bukti profil, kebijakan report scope/period alignment/unit/dimensions, serta bukti kesetaraan akuntansi. Jalankan:

```powershell
.\\.venv\\Scripts\\python.exe .\-m scripts.xbrl.validate_xbrl_mapping_registry .\\data\\mapping-registry.json .\\data\\taxonomy-catalog.json --sector-policy .\\config\\xbrl_sector_accounting_review_policy.json --output .\\data\\mapping-review.json
```

Walaupun metadata review lengkap, validator tetap menetapkan seluruh mapping `runtime_eligible=false`. Aktivasi memerlukan gate aplikasi terpisah dan pemeriksaan independen.
