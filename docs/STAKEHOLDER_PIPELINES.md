# Provider and public-health pipelines

## Provider research pipeline

The provider pipeline generates a cohort-level data-quality summary only. It is
not a clinician dashboard, does not emit patient rows, and does not recommend a
diagnosis, triage, treatment, or action.

```bash
PYTHONPATH=src python scripts/build_provider_research_summary.py \
  --input data/private/derived/mcphases_daily.csv
```

**Data needed:** mcPHASES can support this research-validation layer because it
contains de-identified wearable, hormone, and diary data. A genuine clinician
workflow additionally needs an approved clinical environment, patient consent
or a valid research/legal basis, access control, audit logging, and independent
clinical validation.

## Public-health research pipeline

The public-health pipeline outputs only region/date aggregates and suppresses
groups below the configured minimum size. Its output remains private by default
because small-cell suppression alone is not a full privacy review.

```bash
PYTHONPATH=src python scripts/build_public_health_aggregate.py \
  --input data/private/derived/location_linked_daily.csv \
  --region-column region --date-column date --heat-column heat_z
```

**Data needed:** mcPHASES alone cannot drive this pipeline because its absolute
dates are removed and it does not provide an approved participant-level heat
exposure linkage. For a real government/public-health project, use a separately
consented dataset with an approved region/date weather linkage, a governance
review, and a release policy.

## Shared safety rules

- Never commit raw or derived restricted participant data to Git.
- Never publish a group aggregate before re-identification-risk review.
- Do not represent descriptive aggregates as prevalence, causality, or medical
  risk estimates.
- Keep every clinical or governmental use case under its own data-use,
  governance, and validation plan.
