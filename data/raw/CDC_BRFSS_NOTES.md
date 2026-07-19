# CDC BRFSS extracts — role & limitations

Source: CDC BRFSS via Socrata dataset `dttw-5yxu` (annual, state-level).
Scope: the 11 states covering the 12 HeatCycle anchor cities
(Houston + Dallas both map to Texas).

## Files

| File | Role | Contents |
|------|------|----------|
| `cdc_mentalhealth_states.csv` | **Motivation / context layer** | Depression, "poor mental-health days" (frequent mental distress), Fair/Poor Health. Overall + all breakouts. |
| `cdc_cohort_covariates_female.csv` | **Synthetic-cohort seeding** | Age, BMI, Number of Children (parity proxy), Rent/Own Home (tenure), Employment, Income, Education. Female + Age-Group + Overall marginals. |

## What these are NOT

- **Not per-row benchmark data.** BRFSS is annual, state-level. It cannot
  populate a one-row-per-(participant, day) table. Use it for population
  marginals (cohort seeding) and for the disparate-impact motivation slide only.
- **Not heatwave-conditioned.** Finest time field is `year`; no month/date.
  Nothing here can be attributed to heatwave periods.
- **Not city-level.** State resolution only; Houston and Dallas are one row.

## The single-dimension breakout limitation (important for seeding)

BRFSS aggregate breakouts are one dimension at a time:
`Overall | Age Group | Sex | Race/Ethnicity | Education | Income`.
There is **no crossed cell** — you can get *Female* or *25-34* or *Texas*, never
*Texas females aged 25-34*. When seeding a reproductive-age female cohort you
therefore have female marginals and age marginals **separately**, and combining
them assumes independence (a documentable modeling caveat). For the true joint
distribution, drop to raw BRFSS microdata.

## What BRFSS cannot provide at all (get elsewhere)

- Cycle phase / hormones / contraceptive use → mcPHASES, All of Us, wearables
- Physiological outcomes (HR, HRV, sleep, skin temp, steps) → wearables / mcPHASES
- AC access → American Housing Survey
- Outdoor-occupation exposure → ACS / BLS
- Urban-heat-island % → CDC/EPA overlay

Values are percentages (`data_value_unit` = %), crude prevalence, with
`confidence_limit_low/high` and `sample_size`. Cast to numeric on load.
