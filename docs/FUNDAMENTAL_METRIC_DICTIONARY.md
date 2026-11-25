# Fundamental Metric Dictionary for XBRL Mapping

## Purpose

`config/fundamental_metric_dictionary.json` records the internal meaning and data shape for every metric currently accepted by `scripts.importers.import_fundamentals`. It is a semantic contract for review, not an IDX concept map and not proof that an XBRL fact is equivalent.

## Important restrictions

- A raw XBRL fact may only be considered for a metric explicitly marked `xbrl_direct_fact_allowed=true`; independent concept/filing/sector review is still required.
- PER, PBV, ROE, DER, revenue growth, and earnings growth are derived metrics. They must be calculated by a separately specified and validated pipeline from appropriate inputs, not mapped from one raw concept.
- `dividend` is intentionally unresolved because it may mean total dividend, dividend per share, or dividend yield.
- Net income, equity, and EPS remain blocked for direct mapping until attribution/scope/basis policies are explicitly fixed.
- Sector caveats are review requirements, not an automatic sector classifier.

## Validation

```powershell
.\\.venv\\Scripts\\python.exe .\-m scripts.xbrl.validate_fundamental_metric_dictionary .\\data\\mapping-registry.json .\\config\\fundamental_metric_dictionary.json --output .\\data\\metric-semantic-review.json
```

The tool is read-only. It reports blocked mappings and leaves all mappings runtime-ineligible.

## IDX taxonomy context

IDX describes the taxonomy as a reporting vocabulary spanning financial position, comprehensive income, changes in equity, cash flow, and notes. The IDX Taxonomy 2020 page lists common notes accounts and additional account groups for finance/sharia/financing and insurance entry points. These taxonomy account groups inform what needs review, but they do not by themselves establish one-to-one equivalence to this application's metric codes.

Official references:
- https://www.idx.id/id/perusahaan-tercatat/xbrl/
- https://www.idx.id/media/oxziiysv/04_idx_taxonomy_2020_guide_ver_2.pdf

No taxonomy concept has been mapped in this change. No database, tests, lint, build, or migration are run.
