# mcPHASES wearable-history model

## What is implemented

`scripts/train_mcphases_phase_model.py` builds a real-data research table from
an authorized local mcPHASES download and fits a regularized softmax model. The
target is the next recorded daily cycle-phase label: Menstrual, Follicular,
Fertility, or Luteal.

Inputs are deliberately time-safe:

- wearable readings from the previous day (resting heart rate, RMSSD, wrist
  temperature deviation, sleep score, deep sleep, and restlessness);
- a seven-day prior personal wearable baseline; and
- an optional phase documented on the previous day plus its run length.

HRV and wrist temperature are high-frequency source streams. The pipeline
median-aggregates them by participant and study day; it does not choose one
arbitrary reading. It validates on participants held out entirely from training.

## How to run

```bash
PYTHONPATH=src python scripts/train_mcphases_phase_model.py \
  --root data/private/mcphases
```

The aggregate report is saved only under
`data/private/derived/mcphases_phase_model_validation.json`. It contains no
participant rows and is ignored by Git. The source download and all derived
patient-level tables remain local.

## Decision rule

The model must beat both a naive class-frequency baseline and the simple
previous-phase temporal baseline on a participant-disjoint holdout. If it does
not beat the temporal baseline by at least one percentage point, the pipeline
records `passed: false` and retains the simpler baseline. This stops us from
presenting a more complicated model as an improvement when the data do not
support that claim.

## What it does not prove

mcPHASES has wearable, hormone, and self-reported cycle information, but it
does not supply a valid individual heat-exposure series. This model therefore
validates real wearable/cycle ingestion and temporal prediction only. It does
not validate the HeatCycle heat-effect claim, diagnose menstrual conditions,
predict fertility, or provide medical advice.
