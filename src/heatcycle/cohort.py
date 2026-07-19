"""Synthetic cohort generator — Section 5.

Builds a longitudinal, one-row-per-(participant, day) benchmark table by:

1. Sampling reproductive-age female participants whose demographic / structural
   covariates are drawn from the BRFSS state marginals (``cohort.py`` reads the
   extracts produced earlier; falls back to documented priors where BRFSS has no
   signal — AC access, outdoor occupation, urban-heat-island).
2. Assigning each participant a contiguous warm-season observation window and a
   repeating menstrual cycle, so every participant spans multiple cycles and a
   mix of heatwave / non-heatwave days.
3. Joining real weather + heatwave features from ``weather_daily_flagged`` on
   (city, date).
4. Simulating wearable physiological outcomes from a transparent data-generating
   process that **injects a known cycle-phase x heat interaction** — the signal
   the benchmark exists to let downstream models recover.

The injected interaction is switched off in two situations, which together give
the benchmark its validity controls:

- **Hormonal-contraceptive (HC) users** — cycle physiology is suppressed, so the
  interaction is zero for them even in the positive cohort. They are the built-in
  negative control.
- **The null cohort** (``inject_effect=False``) — the interaction is zero for
  everyone. A correct analysis must find nothing here.

Because the ground-truth coefficients are known (see ``EFFECTS``), the three
validity tests in ``validity.py`` can check that a mixed-effects model recovers
the effect in the positive cohort, finds nothing in the null cohort, and finds
nothing in the HC subgroup.

Nothing here is real physiology. Effect sizes are plausible but illustrative;
this is scaffolding for methods work, not a clinical dataset.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Data-generating coefficients — the ground truth the benchmark hides.
# ---------------------------------------------------------------------------
# Each outcome is: baseline + covariate terms + b_heat*heat_z + b_luteal*luteal
#                  + b_interaction*(luteal*heat_z)*active + noise
# ``active`` is 0 for HC users and for the null cohort. ``heat_z`` is the
# per-city z-score of daily max heat index (so "heat" means "hot for here").
EFFECTS = {
    "resting_HR_bpm": dict(
        base=62.0, b_age=0.15, b_bmi=0.8, b_heat=2.5, b_luteal=1.0,
        b_interaction=1.8, intercept_sd=3.0, noise_sd=2.5,
    ),
    "RMSSD_ms": dict(
        base=45.0, b_age=-0.30, b_bmi=-0.40, b_heat=-3.0, b_luteal=-1.0,
        b_interaction=-2.5, intercept_sd=6.0, noise_sd=5.0,
    ),
    "sleep_efficiency_pct": dict(
        base=88.0, b_age=-0.05, b_bmi=-0.10, b_heat=-1.5, b_luteal=-0.5,
        b_interaction=-1.2, intercept_sd=2.0, noise_sd=2.0, lo=60.0, hi=100.0,
    ),
    "wrist_skin_temp_dev_C": dict(
        # noise_sd kept at a realistic 0.20 C: with a smaller value the sample is
        # so large the null test detects a sub-1% finite-sample artifact.
        base=0.0, b_age=0.0, b_bmi=0.0, b_heat=0.15, b_luteal=0.35,
        b_interaction=0.10, intercept_sd=0.10, noise_sd=0.20,
    ),
    "sleep_duration_min": dict(
        base=420.0, b_age=-1.0, b_bmi=-1.5, b_heat=-8.0, b_luteal=-3.0,
        b_interaction=0.0, intercept_sd=20.0, noise_sd=25.0, lo=180.0, hi=720.0,
    ),
    "steps": dict(
        base=7000.0, b_age=-30.0, b_bmi=-60.0, b_heat=-400.0, b_luteal=0.0,
        b_interaction=0.0, intercept_sd=1500.0, noise_sd=1200.0, lo=0.0, hi=40000.0,
    ),
}

PHASES = ["menstrual", "follicular", "ovulatory", "luteal"]
AGE_MIN, AGE_MAX = 18, 44  # reproductive age


@dataclass
class CohortConfig:
    n_participants: int = 250
    window_days: int = 84          # ~3 cycles; contiguous within one summer
    hc_fraction: float = 0.25      # hormonal-contraceptive users (null control)
    validated_fraction: float = 0.15  # hormone-confirmed phase (confidence=1.0)
    inject_effect: bool = True     # False => the null cohort
    label_noise: float = 0.0       # P(observed phase misclassified) for non-validated
    seed: int = 20260718
    years: tuple[int, ...] = (2020, 2021, 2022, 2023, 2024, 2025)
    # Structural covariate priors where BRFSS is silent. ac_access probability is
    # keyed loosely to climate via city (hot places have more AC).
    ac_access_by_climate: dict = field(default_factory=lambda: {
        "arid": 0.95, "semi_arid": 0.85, "humid_subtropical": 0.92,
        "humid_continental": 0.80, "marine_west_coast": 0.45,
    })
    p_outdoor_occupation: float = 0.12


# ---------------------------------------------------------------------------
# BRFSS-seeded covariate samplers
# ---------------------------------------------------------------------------
def _distribution_from_brfss(
    brfss: pd.DataFrame, topic: str, state: str, sex: str = "Female",
) -> dict[str, float] | None:
    """Return {response: probability} for a topic/state from BRFSS female
    marginals, averaged across available years. None if unavailable."""
    sub = brfss[(brfss["topic"] == topic) & (brfss["locationdesc"] == state)
                & (brfss["break_out"] == sex)]
    if sub.empty:
        return None
    shares = sub.groupby("response")["data_value"].mean()
    total = shares.sum()
    if total <= 0:
        return None
    return (shares / total).to_dict()


# Midpoints for turning BRFSS categorical responses into numbers.
_BMI_MID = {
    "Underweight (BMI 12.0-18.4)": 17.5, "Normal Weight (BMI 18.5-24.9)": 22.0,
    "Overweight (BMI 25.0-29.9)": 27.5, "Obese (BMI 30.0 - 99.8)": 33.0,
}
_PARITY_MAP = {
    "None": 0, "One child": 1, "Two children": 2, "Three children": 3,
    "Four children": 4, "Five or more children": 5,
}


def _sample_bmi(rng, dist: dict | None) -> float:
    if not dist:
        return float(np.clip(rng.normal(27, 5), 15, 55))
    cats = [c for c in dist if c in _BMI_MID]
    if not cats:
        return float(np.clip(rng.normal(27, 5), 15, 55))
    p = np.array([dist[c] for c in cats]); p = p / p.sum()
    cat = rng.choice(cats, p=p)
    return float(np.clip(rng.normal(_BMI_MID[cat], 2.0), 15, 55))


def _sample_parity(rng, dist: dict | None) -> int:
    if not dist:
        return int(rng.integers(0, 3))
    cats = [c for c in dist if c in _PARITY_MAP]
    if not cats:
        return int(rng.integers(0, 3))
    p = np.array([dist[c] for c in cats]); p = p / p.sum()
    return _PARITY_MAP[rng.choice(cats, p=p)]


# ---------------------------------------------------------------------------
# Cycle model
# ---------------------------------------------------------------------------
def _phase_for_cycle_day(cycle_day: int, cycle_length: int) -> str:
    """Map a day within the cycle to a phase. Ovulation ~ length-14."""
    ovulation = cycle_length - 14
    if cycle_day <= 5:
        return "menstrual"
    if cycle_day < ovulation:
        return "follicular"
    if abs(cycle_day - ovulation) <= 1:
        return "ovulatory"
    return "luteal"


def _cycle_series(rng, n_days: int, cycle_length: int, start_day: int) -> tuple[np.ndarray, list[str]]:
    days = ((np.arange(n_days) + start_day - 1) % cycle_length) + 1
    phases = [_phase_for_cycle_day(int(d), cycle_length) for d in days]
    return days, phases


def _apply_label_noise(rng, phases: list[str], noise: float) -> list[str]:
    if noise <= 0:
        return list(phases)
    out = []
    for p in phases:
        if rng.random() < noise:
            i = PHASES.index(p)
            nbr = PHASES[max(0, min(len(PHASES) - 1, i + rng.choice([-1, 1])))]
            out.append(nbr)
        else:
            out.append(p)
    return out


# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------
def generate_cohort(
    weather: pd.DataFrame,
    cities: pd.DataFrame,
    brfss: pd.DataFrame | None = None,
    config: CohortConfig | None = None,
) -> pd.DataFrame:
    """Generate the synthetic longitudinal cohort joined to real weather.

    Parameters
    ----------
    weather : the flagged daily weather table (needs city, date, heat_index_max_F,
        the heatwave flags, and the lag columns).
    cities  : city -> state / climate_type / lat / lon.
    brfss   : optional female-marginal covariate table for BMI / parity seeding.
    config  : CohortConfig; defaults if None.
    """
    cfg = config or CohortConfig()
    rng = np.random.default_rng(cfg.seed)

    weather = weather.copy()
    weather["date"] = pd.to_datetime(weather["date"])
    # Per-city heat z-score: "hot for here", the driver of the DGP.
    g = weather.groupby("city")["heat_index_max_F"]
    weather["heat_z"] = (weather["heat_index_max_F"] - g.transform("mean")) / g.transform("std")

    city_meta = cities.set_index("city")[["state", "climate_type"]].to_dict("index")
    city_list = list(city_meta.keys())

    # Precompute, per (city, year), the valid window start range.
    rows = []
    for pid in range(cfg.n_participants):
        city = city_list[pid % len(city_list)]  # balanced across cities
        state = city_meta[city]["state"]
        climate = city_meta[city]["climate_type"]
        year = int(rng.choice(cfg.years))

        wsub = weather[(weather["city"] == city) & (weather["date"].dt.year == year)]
        wsub = wsub.sort_values("date").reset_index(drop=True)
        if len(wsub) < cfg.window_days:
            continue
        start_idx = int(rng.integers(0, len(wsub) - cfg.window_days + 1))
        window = wsub.iloc[start_idx:start_idx + cfg.window_days].reset_index(drop=True)

        # Covariates
        bmi_dist = _distribution_from_brfss(brfss, "BMI Categories", state) if brfss is not None else None
        par_dist = _distribution_from_brfss(brfss, "Number of Children", state) if brfss is not None else None
        age = int(rng.integers(AGE_MIN, AGE_MAX + 1))
        bmi = _sample_bmi(rng, bmi_dist)
        parity = _sample_parity(rng, par_dist)
        ac_access = int(rng.random() < cfg.ac_access_by_climate.get(climate, 0.8))
        occupation_outdoor = int(rng.random() < cfg.p_outdoor_occupation)
        uhi = float(np.clip(rng.normal(45, 15), 0, 100))

        is_hc = bool(rng.random() < cfg.hc_fraction)
        # Phase-label provenance -> confidence.
        u = rng.random()
        if u < cfg.validated_fraction:
            phase_confidence, method = 1.0, "hormone"
        elif u < cfg.validated_fraction + 0.5:
            phase_confidence, method = 0.7, "wearable"
        else:
            phase_confidence, method = 0.3, "self_report"

        cycle_length = int(np.clip(round(rng.normal(28, 2)), 24, 35))
        start_day = int(rng.integers(1, cycle_length + 1))
        cycle_day, true_phase = _cycle_series(rng, cfg.window_days, cycle_length, start_day)
        # Observed phase = true unless hormone-validated (which is exact); apply
        # label noise only to non-validated participants.
        if method == "hormone":
            obs_phase = list(true_phase)
        else:
            obs_phase = _apply_label_noise(rng, true_phase, cfg.label_noise)

        # participant random intercepts, one per outcome
        intercepts = {o: rng.normal(0, EFFECTS[o]["intercept_sd"]) for o in EFFECTS}

        heat_z = window["heat_z"].to_numpy()
        # cycle physiology only for non-HC; interaction only when injected & non-HC
        phase_effect_active = 0.0 if is_hc else 1.0
        interaction_active = (0.0 if (is_hc or not cfg.inject_effect) else 1.0)
        luteal = np.array([1.0 if p == "luteal" else 0.0 for p in true_phase])

        out = {}
        for o, c in EFFECTS.items():
            val = (
                c["base"]
                + intercepts[o]
                + c["b_age"] * (age - 30)
                + c["b_bmi"] * (bmi - 25)
                + c["b_heat"] * heat_z
                + c["b_luteal"] * luteal * phase_effect_active
                + c["b_interaction"] * luteal * heat_z * interaction_active
                + rng.normal(0, c["noise_sd"], size=cfg.window_days)
            )
            if "lo" in c:
                val = np.clip(val, c["lo"], c["hi"])
            out[o] = val

        block = pd.DataFrame({
            "participant_id": f"P{pid:04d}",
            "date": window["date"].values,
            "city": city,
            "state": state,
            "day_in_study": np.arange(1, cfg.window_days + 1),
            "cycle_day": cycle_day,
            "cycle_length_days": cycle_length,
            "phase": obs_phase,
            "phase_confidence": phase_confidence,
            "hormonal_contraceptive_user": int(is_hc),
            # weather / exposure (joined from real data)
            "T_max_C": window["T_max_C"].values,
            "T_min_C": window["T_min_C"].values,
            "T_mean_C": window["T_mean_C"].values,
            "heat_index_max_F": window["heat_index_max_F"].values,
            "relative_humidity_mean": window["RH_mean_pct"].values,
            "heat_z": heat_z,
            "heatwave_flag_absolute": window["heatwave_flag_absolute"].values,
            "heatwave_flag_percentile": window["heatwave_flag_percentile"].values,
            "heatwave_day_number": window["heatwave_day_number"].values,
            "lag1_T_max_C": window["lag1_T_max_C"].values,
            "lag2_T_max_C": window["lag2_T_max_C"].values,
            "lag3_T_max_C": window["lag3_T_max_C"].values,
            # outcomes
            **out,
            # covariates
            "age_years": age,
            "age_group": pd.cut([age], bins=[17, 24, 34, 44], labels=["18-24", "25-34", "35-44"])[0],
            "bmi": round(bmi, 1),
            "parity": parity,
            "ac_access": ac_access,
            "occupation_outdoor": occupation_outdoor,
            "housing_urban_heat_island_pct": round(uhi, 1),
            # provenance / bookkeeping
            "phase_label_method": method,
            "cohort_label": "positive" if cfg.inject_effect else "null",
        })
        rows.append(block)

    cohort = pd.concat(rows, ignore_index=True)
    return cohort
