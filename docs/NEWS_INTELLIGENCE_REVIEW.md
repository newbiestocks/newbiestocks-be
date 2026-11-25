# News Intelligence Review Pipeline

## Tujuan

`scripts.research.review_news_intelligence` menormalkan metadata artikel yang sudah dikumpulkan secara terpisah, memeriksa sumber dan domain, menghapus duplikasi kandidat, mencocokkan alias emiten secara exact, mengelompokkan tema berita, dan memberi sentiment candidate yang transparan.

Tool ini offline. Tidak mengambil berita, tidak scraping, tidak menghubungi URL, tidak menulis database, dan tidak mengeluarkan sinyal transaksi.

## Input

- Artikel: `schema_version=1`, `articles[]`; setiap artikel memerlukan `article_id`, `source_id`, `url` HTTPS, `title`, `published_at`, dan `fetched_at` timezone-aware. `summary` opsional.
- Source registry: `schema_version=1`, `sources[]`; setiap sumber harus `review_status=approved`, memiliki `reviewer`, `evidence`, dan `allowed_domains[]`.
- Issuer aliases: `schema_version=1`, `issuers[]`; setiap emiten perlu `review_status=approved`, `reviewer`, `evidence`, dan `aliases[]`. Sector profile hanya metadata tambahan dan tidak digunakan untuk menebak dampak.
- Lexicon opsional: `positive[]` dan `negative[]`. Jika tidak diberikan, digunakan lexicon kecil Indonesia/Inggris yang tertanam pada script.

Approval registry adalah bukti review internal; tool tidak mengautentikasi sumber atau bukti eksternal.

## Perintah PowerShell

```powershell
.\.venv\Scripts\python.exe -m scripts.research.review_news_intelligence .\data\articles.json .\config\news-source-registry.json .\config\issuer-aliases.json --as-of 2026-11-25T16:00:00+07:00 --output .\data\news-review.json
```

Timestamp hanya contoh format, bukan berita aktual.

## Yang dihasilkan

- Source provenance, canonical HTTPS URL, published/fetched timestamps, content SHA-256.
- Exact issuer alias matches; no fuzzy ticker/company inference.
- Event categories: financial results, corporate action, regulatory, management, macro, operations.
- Explainable keyword sentiment score (-1..+1) beserta kata yang cocok.
- Duplicate and validation issues.

## Keterbatasan

Sentiment lexicon bukan model NLP finansial, tidak memahami negasi, sarkasme, konteks kalimat, atau dampak berita. Kecocokan alias exact bisa melewatkan variasi nama dan memerlukan review untuk nama ambigu. Pengelompokan tema berbasis kata kunci. Belum ada provider ingestion, RSS scheduling, article full-text extraction, issuer impact model, IHSG time series, event study, ataupun correlation/causality.

Semua artikel berstatus `needs_human_review` dan `runtime_eligible=false`. Tidak ada data dummy, test, lint, build, atau migration.
