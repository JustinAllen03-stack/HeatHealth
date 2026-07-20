# HeatCycle

**An open benchmark for testing whether physiological heat-strain response varies
by menstrual cycle phase.**

Reproductive-age women are largely absent from heat-health guidelines, and there
is no standard way to evaluate models of cycle-phase-conditioned heat strain.
HeatCycle is a reusable piece of scientific infrastructure for that gap: real
weather exposure + a synthetic longitudinal cohort with a *known, hidden*
cycle-phase × heat interaction, plus the eval pipeline that scores whether a
model can recover it — and correctly find nothing in the negative controls.

> Synthetic physiology; real weather and demographic marginals. Not for clinical
> or individual use. See `data/processed/DATASHEET.md`.

## What's in the box

```
src/heatcycle/         # library
  weather.py           # Open-Meteo client + NWS heat index (offline-testable)
  heatwave.py          # absolute / percentile flags, sustained-event numbering, lags
  cohort.py            # synthetic cohort generator (BRFSS-seeded, real weather join)
  validity.py          # the three validity tests (recovery / null / HC subgroup)
tests/                 # 26 tests, all offline
notebooks/
  01_pull_weather.ipynb
scripts/
  build_cohort.py      # regenerate the cohorts from inputs
  run_eval.py          # run the validity suite, emit a report
data/
  raw/                 # weather (real), heatwave-flagged weather, cities, BRFSS extracts
  processed/           # cohort_positive / cohort_null + DATASHEET.md
```

## The pipeline

```
Open-Meteo (real ERA5)  ─►  weather_daily.parquet
        │  heatwave.py
        ▼
weather_daily_flagged.parquet ──┐
                                │  cohort.py  ◄── BRFSS female marginals (real)
                                ▼
        cohort_positive.parquet  /  cohort_null.parquet
                                │  validity.py
                                ▼
                    recovery / null / HC-subgroup tests
```

## Quickstart

Requires Python ≥3.9 and a recent pip (editable install of a `pyproject`-only
project needs PEP 660 support — upgrade pip first on older environments):

```bash
python -m venv .venv && source .venv/bin/activate
pip install -U pip                       # required on stock Python 3.9 venvs
pip install -e ".[notebook,test]"
pytest                                   # 26 tests
python scripts/run_eval.py --out eval_report.md
```

To regenerate the cohorts from the input layers:

```bash
python scripts/build_cohort.py --n 300 --csv
```

## Interpretable ML baseline

`scripts/train_ml_baseline.py` adds a dependency-light machine-learning baseline
for the canonical outcome, `resting_HR_bpm`. It uses participant-disjoint
train/test splitting (so longitudinal rows from the same person never appear in
both sets) and learns an explicit heat × luteal × non-HC feature. It then runs
the recovery, null, and hormonal-contraceptive placebo checks as participant-level
bootstrap estimates.

```bash
PYTHONPATH=src python scripts/train_ml_baseline.py --outdir outputs/ml_baseline
```

This is a benchmark model on simulated physiology, not a diagnostic or clinical
decision model. The JSON output records feature coefficients for easy review and
reproducibility.

For the stronger, multi-outcome version (HR, HRV, sleep efficiency, skin
temperature, plus two null distractors), run:

```bash
PYTHONPATH=src python scripts/train_multitask_model.py --outdir outputs/multitask_model
```

It evaluates recovery, all-null, and hormonal-contraceptive placebo controls for
every output in one reproducible report.

### Personalized wearable baseline

For prediction (a different goal from interaction inference), the model can use
the first seven *prior* wearable observations for a new participant to calibrate
their stable baseline, then score only future days. This is particularly useful
for transfer to a new city, but cannot make predictions before a person has any
measurements.

```bash
PYTHONPATH=src python scripts/run_enhanced_validation.py
```

### Reusable scenario test suite

Run all benchmark cases in one command: expected multi-outcome recovery, null
and hormonal-contraceptive controls, distractor outcomes, participant holdout,
unseen-city transfer, and phase-label-noise stress testing. The command exits
non-zero when a required gate fails and writes a JSON report suitable for CI.

```bash
PYTHONPATH=src python scripts/run_model_scenarios.py --out outputs/model_scenario_suite.json
```

## Patient-facing research prototype

The included patient-facing page is an explicitly non-clinical **research demo**.
It uses seven prior wearable days to calibrate a personal baseline, then shows
descriptive heat context and wearable differences for a later study day. It does
not diagnose, score health risk, triage, or provide treatment advice; the cohort
physiology is synthetic.

```bash
PYTHONPATH=src python scripts/build_patient_demo.py --participant P0000
```

Read [`docs/PATIENT_PROTOTYPE_READINESS.md`](docs/PATIENT_PROTOTYPE_READINESS.md)
before considering real data or patient use.

For a staged path from synthetic data to controlled-access validation and a
consented study, read [`docs/REAL_DATA_ACQUISITION.md`](docs/REAL_DATA_ACQUISITION.md).

Once you have accepted the mcPHASES data-use agreement and downloaded the files
to the ignored `data/private/mcphases/` directory, inventory their schema without
exporting participant values:

```bash
PYTHONPATH=src python scripts/check_mcphases_access.py
```

The real-data research model aggregates daily wearable history (resting HR,
HRV, wrist-temperature deviation, and sleep) and forecasts the next recorded
cycle-phase label with a participant-disjoint holdout. It uses only information
available through the previous day, including an optional previously logged
phase. Run it locally; its report is deliberately written inside ignored
`data/private/`:

```bash
PYTHONPATH=src python scripts/train_mcphases_phase_model.py --root data/private/mcphases
```

See [`docs/MCPHASES_AI_MODEL.md`](docs/MCPHASES_AI_MODEL.md) for the exact
task, validation gate, and limitations.

## Provider and public-health research infrastructure

Provider and public-health pipelines are deliberately separate from the
patient-facing prototype. The provider layer produces cohort data-quality
metadata; the public-health layer produces private, small-cell-suppressed
region/date aggregates. Neither is clinical decision support or an individual
risk product. See [`docs/STAKEHOLDER_PIPELINES.md`](docs/STAKEHOLDER_PIPELINES.md).

## Validity — the point of the benchmark

A model of cycle-phase × heat strain is only trustworthy if, on data where the
answer is known, it (1) recovers the effect, (2) finds nothing when there is
nothing, and (3) finds nothing in hormonal-contraceptive users (whose cycle
physiology is suppressed — the built-in negative control). On the shipped
cohorts, the canonical outcome `resting_HR_bpm` recovers **+1.803** against a
ground-truth **+1.8**, with both controls cleanly null. Full table and the one
documented caveat are in `data/processed/DATASHEET.md`.

## Data sources & attribution

- **Weather**: Open-Meteo historical archive (ERA5 / ERA5-Land), CC BY 4.0.
- **Demographic marginals**: US CDC BRFSS (`dttw-5yxu`), public domain. See
  `data/raw/CDC_BRFSS_NOTES.md` for the single-dimension-breakout limitation.

## License

Code: MIT. Data: CC BY 4.0. See `LICENSE`.
