# XBRL Sector Accounting Review Policy

## Scope

This policy defines accounting review archetypes for mapping review. It does not define issuer classifications and does not claim to be the official IDX-IC taxonomy. The issuer's actual sector classification must be obtained independently from an authoritative IDX source with an effective date.

Profiles cover banking, insurance, securities/investment services, financing/multifinance, and non-financial operating issuers. They are checklists of comparability risks, not a complete industry taxonomy. Mixed or diversified groups require manual review.

## Why sector separation matters

- **Banking:** deposits, funding, loan receivables, expected credit losses, regulatory capital, and interest income presentation make generic DER/revenue assumptions unsafe.
- **Insurance:** insurance contract liabilities, reinsurance, insurance service result, and solvency measures are not interchangeable with ordinary industrial-company accounts.
- **Securities:** custody/client assets, segregated funds, trading gains, commissions, and settlement balances need recognition and scope review.
- **Financing:** receivables, lease assets, borrowings, impairment, and interest/fee income require explicit numerator and revenue definitions.
- **Non-financial operating issuers:** debt versus total liabilities, inventory/PPE, leases, revenue recognition, and sector-specific assets still need review.

The JSON policy contains detailed checklists and metric cautions for each profile.

## Approval provenance

A mapping marked approved must include:
- effective-dated issuer classification source
- issuer profile and supporting evidence
- report/consolidation scope policy
- period alignment policy
- unit and dimensions policy
- accounting equivalence evidence
- reviewer and review timestamp

A profile is a review archetype, not a substitute for an issuer's official sector code.

## Validation

```powershell
.\\.venv\\Scripts\\python.exe .\-m scripts.xbrl.validate_xbrl_mapping_registry .\\data\\mapping-registry.json .\\data\\taxonomy-catalog.json --sector-policy .\\config\\xbrl_sector_accounting_review_policy.json --output .\\data\\mapping-review.json
```

The validator remains read-only and always reports `runtime_eligible=0`. Complete metadata does not prove accounting equivalence. A separate runtime activation gate and independent review would be required in a later integration.

## Explicit non-goals

No sector concept mappings are seeded. No issuer is classified from ticker, company name, or XBRL entry point. No formulas, unit conversions, aggregations, database writes, scoring, or trading signals are produced. No dummy data, tests, lint, build, or migrations are included.
