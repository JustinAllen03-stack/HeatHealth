# HeatCycle Synthetic Cohort — Datasheet

A synthetic, longitudinal (one-row-per-participant-per-day) benchmark for testing
whether physiological heat-strain response varies by **menstrual cycle phase**,
controlling for age and structural exposure. Built for methods work: it lets a
downstream model be scored on whether it can recover a *known* cycle-phase × heat
interaction, distinguish it from a null, and correctly find nothing in a negative
control.

> **This is not real physiological data.** Effect sizes are plausible but
> illustrative. Nothing here should be used for clinical or individual decisions.
> Weather and demographic *marginals* are real (see Provenance); the per-person
> physiology is simulated.

## Files

| File | Rows | What |
|------|------|------|
| `cohort_positive.parquet` / `.csv` | 25,200 | 300 participants, injected cycle×heat effect (non-HC). |
| `cohort_null.parquet` / `.csv`     | 25,200 | 300 participants, **no** injected effect anywhere. |

Each cohort: 300 participants × an 84-day contiguous warm-season window (~3
menstrual cycles), joined to real Open-Meteo weather for the participant's city.

## Provenance (what is real vs. simulated)

- **Real**: daily weather + heatwave features (Open-Meteo / ERA5, via
  `weather_daily_flagged.parquet`); demographic marginals used to seed BMI and
  parity (CDC BRFSS female state marginals, `cdc_cohort_covariates_female.csv`).
- **Simulated**: all cycle-phase variables, all physiological outcomes, and the
  structural covariates BRFSS does not carry (AC access, outdoor occupation,
  urban-heat-island %), drawn from documented priors in `cohort.CohortConfig`.

## Column groups

- **IDs / time**: `participant_id`, `date`, `city`, `state`, `day_in_study`
- **Cycle**: `phase`, `cycle_day`, `cycle_length_days`, `phase_confidence`
  (1.0 hormone-validated / 0.7 wearable-inferred / 0.3 self-report),
  `phase_label_method`, `hormonal_contraceptive_user`
- **Exposure** (real): `T_max_C`, `T_min_C`, `T_mean_C`, `heat_index_max_F`,
  `relative_humidity_mean`, `heat_z` (per-city z-score; the DGP's heat driver),
  `heatwave_flag_absolute`, `heatwave_flag_percentile`, `heatwave_day_number`,
  `lag1/2/3_T_max_C`
- **Outcomes** (simulated wearables): `resting_HR_bpm`, `RMSSD_ms`,
  `sleep_efficiency_pct`, `wrist_skin_temp_dev_C`, `sleep_duration_min`, `steps`
- **Covariates**: `age_years`, `age_group`, `bmi`, `parity`, `ac_access`,
  `occupation_outdoor`, `housing_urban_heat_island_pct`
- **Bookkeeping**: `cohort_label` (positive / null)

## The data-generating process

Each outcome = baseline + covariate terms + `b_heat·heat_z` + `b_luteal·luteal`
+ `b_interaction·(luteal·heat_z)·active` + participant random intercept + noise.
`active` is 0 for HC users and for the entire null cohort. Ground-truth
coefficients live in `heatcycle.cohort.EFFECTS`. The injected interaction (luteal
phase amplifies heat's effect) is the signal the benchmark hides:

| Outcome | Injected interaction (truth) |
|---|---|
| `resting_HR_bpm` | +1.8 |
| `RMSSD_ms` | −2.5 |
| `sleep_efficiency_pct` | −1.2 |
| `wrist_skin_temp_dev_C` | +0.10 |

`sleep_duration_min` and `steps` have **no** interaction by design (realistic
distractor columns).

## Validity (the definition of "correct")

Model: `outcome ~ heat_z * luteal + (1 | participant_id)` (see
`heatcycle.validity`). Results on the shipped cohorts (n=300 each):

| Outcome | Recovery (truth) | Null | HC subgroup |
|---|---|---|---|
| `resting_HR_bpm` | **+1.803** (+1.8) ✅ | +0.027, incl. 0 ✅ | −0.052, incl. 0 ✅ |
| `RMSSD_ms` | **−2.517** (−2.5) ✅ | +0.090, incl. 0 ✅ | −0.077, incl. 0 ✅ |
| `sleep_efficiency_pct` | **−1.185** (−1.2) ✅ | −0.054, incl. 0 ✅ | −0.006, incl. 0 ✅ |
| `wrist_skin_temp_dev_C` | **+0.099** (+0.10) ✅ | +0.008, excl. 0 ⚠️ | +0.002, incl. 0 ✅ |

`resting_HR_bpm` is the **canonical** validity outcome — it passes all three tests
cleanly under both mixed-effects and cluster-robust fixed-effects estimators.

**The one caveat, stated plainly:** `wrist_skin_temp_dev_C` has such low noise that
at n=25,200 the mixed-effects null test flags a sub-1% finite-sample artifact
(+0.008, ~8% of the +0.10 signal) as non-zero. It is not a real effect:
`heat_z` and `luteal` are uncorrelated (r=−0.007), and under cluster-robust
participant-fixed-effects OLS the null CI is [−0.0002, +0.017] and **includes
zero**. Use the FE-OLS estimator, or `resting_HR_bpm`, when the null control must
be exact.

## Known limitations

1. **Synthetic physiology.** Do not use for clinical claims.
2. **Heatwave-*flag* days are rare per participant** (~2–4%), because the
   percentile flag is the 97.5th percentile by construction. Continuous heat
   exposure (`heat_z`) varies fully, which is what the DGP and recovery use. Lower
   the percentile or use `heatwave_flag_absolute` if you need more flagged days.
3. **BRFSS seeding uses single-dimension marginals** (female OR age, never
   crossed) → age and sex composition assume independence within state. See
   `data/raw/CDC_BRFSS_NOTES.md`.
4. **Phase labels are currently exact** for all confidence levels
   (`label_noise=0`); `phase_confidence` is a provenance flag. Calibrated label
   noise is a supported option (`CohortConfig.label_noise`) but off by default so
   validity tests are clean.
5. **ERA5 weather** is grid-cell, not station (see the weather bundle README).

## Reproduce

```python
from heatcycle.cohort import CohortConfig, generate_cohort
from heatcycle.validity import run_all
import pandas as pd

w = pd.read_parquet("data/raw/weather_daily_flagged.parquet")
c = pd.read_csv("data/raw/cities.csv")
b = pd.read_csv("data/raw/cdc_cohort_covariates_female.csv")
pos  = generate_cohort(w, c, b, CohortConfig(n_participants=300, seed=101, inject_effect=True))
null = generate_cohort(w, c, b, CohortConfig(n_participants=300, seed=202, inject_effect=False))
run_all(pos, null, outcome="resting_HR_bpm", expected_sign=+1)
```
