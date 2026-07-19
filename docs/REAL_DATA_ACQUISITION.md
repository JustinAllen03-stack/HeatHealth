# Real physiology data acquisition plan

## Boundary

Do **not** collect, commit, or upload identifiable participant data into this
repository. The current data are synthetic and are appropriate only for testing
software behavior and research workflows.

This is an operational research plan, not legal or regulatory advice. Obtain
institutional privacy, ethics, security, and clinical review before enrolling
participants or receiving protected health information.

## Step 1 - Research validation with an existing controlled-access dataset

Use [mcPHASES](https://physionet.org/content/mcphases/1.0.0/) to test data
ingestion and model behavior against real wearable, hormone, glucose, and
self-report signals. Access requires a registered account and acceptance of the
dataset's data use agreement. Keep it in controlled storage and record dataset
version, access terms, and preprocessing decisions.

After the authorized download is placed in `data/private/mcphases/`, run the
metadata-only inventory (the directory is ignored by Git):

```bash
PYTHONPATH=src python scripts/check_mcphases_access.py \
  --root data/private/mcphases --out outputs/mcphases_inventory.json
```

The inventory records filenames and column names, not participant-level values.
Use it with the official data dictionary to create a versioned, study-specific
preprocessing map; do not infer raw file schemas before access is authorized.

The repo includes a reviewed-mapping pipeline for that next step. Copy
`config/mcphases_mapping.template.json`, replace its placeholders only after
schema review, and generate an ignored daily table plus a metadata-only report:

```bash
PYTHONPATH=src python scripts/prepare_mcphases_daily.py \
  --mapping config/mcphases_mapping.json
```

The raw and derived participant-level tables remain in `data/private/`; only the
schema/coverage report belongs outside that protected directory.

This can validate the research pipeline; it is not sufficient to claim clinical
performance or to launch a patient product. The dataset has 42 young adult
Canadian menstruators and may not represent the intended population, devices,
geographies, or heat conditions.

**Important for HeatCycle:** mcPHASES replaces absolute dates with relative
`day_in_study` values as part of its de-identification. Do not attempt to infer
or reconstruct a participant's weather exposure from public weather history.
Use mcPHASES to validate wearable/hormone/cycle handling, not the heat-exposure
claim. A heat-health model needs a separately consented study with an approved
city-level or location-aware weather linkage.

## Step 2 - Prospective, consented pilot study

Partner with an academic investigator, clinical site, or IRB-capable research
organization. Before collecting data, define:

| Component | Minimum decision before enrollment |
|---|---|
| Intended use | Research question and prohibited claims; no diagnostic or treatment use. |
| Population | Inclusion/exclusion criteria and an equitable recruitment plan. |
| Consent | What is collected, why, retention, sharing, withdrawal, and contact route. |
| Signals | Wearable HR/HRV/sleep/activity/temperature; participant-entered symptoms and cycle data; optional hormone measurements only with approved protocol. |
| Exposure | Coarsened location or participant-approved city-level weather linkage; avoid exact location unless justified. |
| Safety | Escalation protocol for concerning symptom reports; a human study team, not the model, owns participant contact. |
| Governance | IRB/ethics approval, data-use agreements, access roles, encryption, audit logs, retention/deletion plan. |

The FDA's guidance on remote digital-health technologies is a useful starting
point for how devices are used to acquire data in clinical investigations. For
US health-system data, HIPAA research/de-identification requirements may apply.

## Step 3 - Validate before patient use

Before any patient-facing claim, hold out a full independent study or site and
evaluate:

- data completeness and device-specific missingness;
- calibration and uncertainty, not only average error;
- performance by age, race/ethnicity where ethically collected, geography,
  climate, device, and hormonal-contraceptive status;
- false alerts and usability burden;
- clinician and participant understanding of what the system cannot tell them;
- privacy/security controls and incident response.

Only after that evidence and a product-specific regulatory review should the
team determine whether a patient-facing predictive function is appropriate.

## Data contract for the next ingestion adapter

Use a de-identified participant ID and a day-level table. Keep direct identifiers
and any re-identification key outside the analytics environment.

Required fields: `participant_id`, `date` or relative study day, city-level
exposure, wearable source/device version, HR/HRV/sleep measures, data-quality
flags, consent version, and provenance. Cycle phase, symptoms, and hormone
measures should retain their measurement method and confidence rather than being
treated as ground truth.

## Official references

- [mcPHASES on PhysioNet](https://physionet.org/content/mcphases/1.0.0/)
- [HHS guidance on HIPAA de-identification](https://www.hhs.gov/hipaa/for-professionals/special-topics/de-identification/index.html)
- [HHS guidance on HIPAA research](https://www.hhs.gov/hipaa/for-professionals/privacy/guidance/research/index.html)
- [FDA guidance on remote digital health technologies in clinical investigations](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/digital-health-technologies-remote-data-acquisition-clinical-investigations)
- [NIH participant privacy best practices](https://grants.nih.gov/policy-and-compliance/policy-topics/sharing-policies/dms/privacy/best-practices)
