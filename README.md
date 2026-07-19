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
src/heatcycle/         # library (Python backend / benchmark)
  weather.py           # Open-Meteo client + NWS heat index (offline-testable)
  heatwave.py          # absolute / percentile flags, sustained-event numbering, lags
  cohort.py            # synthetic cohort generator (BRFSS-seeded, real weather join)
  validity.py          # the three validity tests (recovery / null / HC subgroup)
frontend/              # research showcase site (Vite + TanStack Start + React)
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

## Frontend showcase

The `frontend/` app is the HeatCycle research site (Lovable / TanStack Start).
It does **not** import or modify `src/heatcycle/` at runtime. Showcase numbers
are synced from the backend datasets into
`frontend/src/data/generatedFromBackend.ts`:

```bash
python scripts/sync_frontend_data.py   # after regenerating cohorts / eval
cd frontend && bun install && bun run dev
```

See `frontend/README.md` for details.

## License

Code: MIT. Data: CC BY 4.0. See `LICENSE`.
