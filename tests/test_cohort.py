"""Tests for the synthetic cohort generator and its validity controls.

The heavier recovery/null/HC checks run on a small fast cohort so the suite stays
quick while still exercising the real data-generating process end to end.
"""

import numpy as np
import pandas as pd
import pytest

from heatcycle.cohort import CohortConfig, generate_cohort, _phase_for_cycle_day
from heatcycle.heatwave import flag_heatwaves
from heatcycle.validity import run_all


# ---------------------------------------------------------------------------
# Small synthetic weather fixture (no network): 3 cities x 2 summers.
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def weather():
    rng = np.random.default_rng(0)
    frames = []
    cities = {"Hotville": 100.0, "Midtown": 88.0, "Coolby": 74.0}
    for city, base in cities.items():
        for year in (2022, 2023):
            dates = pd.date_range(f"{year}-05-01", f"{year}-09-30", freq="D")
            n = len(dates)
            tmax_f = base + 12 * np.sin(np.arange(n) * np.pi / 60) + rng.normal(0, 4, n)
            frames.append(pd.DataFrame({
                "city": city, "date": dates, "year": year,
                "T_max_F": tmax_f,
                "T_max_C": (tmax_f - 32) * 5 / 9,
                "T_min_C": (tmax_f - 20 - 32) * 5 / 9,
                "T_mean_C": (tmax_f - 10 - 32) * 5 / 9,
                "heat_index_max_F": tmax_f + rng.normal(0, 1, n),
                "RH_mean_pct": rng.uniform(20, 60, n),
            }))
    w = pd.concat(frames, ignore_index=True)
    return flag_heatwaves(w, percentile=90.0, min_duration=2)


@pytest.fixture(scope="module")
def cities():
    return pd.DataFrame({
        "city": ["Hotville", "Midtown", "Coolby"],
        "state": ["Arizona", "Texas", "Washington"],
        "lat": [33.0, 32.0, 47.0], "lon": [-112.0, -96.0, -122.0],
        "climate_type": ["arid", "humid_subtropical", "marine_west_coast"],
    })


class TestCycleModel:
    def test_phase_boundaries(self):
        # 28-day cycle -> ovulation at day 14.
        assert _phase_for_cycle_day(1, 28) == "menstrual"
        assert _phase_for_cycle_day(5, 28) == "menstrual"
        assert _phase_for_cycle_day(10, 28) == "follicular"
        assert _phase_for_cycle_day(14, 28) == "ovulatory"
        assert _phase_for_cycle_day(20, 28) == "luteal"
        assert _phase_for_cycle_day(28, 28) == "luteal"


class TestStructure:
    def test_shape_and_columns(self, weather, cities):
        cfg = CohortConfig(n_participants=12, window_days=56, seed=1)
        df = generate_cohort(weather, cities, brfss=None, config=cfg)
        assert (df.groupby("participant_id").size() == 56).all()
        for col in [
            "participant_id", "date", "city", "state", "day_in_study",
            "phase", "cycle_day", "cycle_length_days", "phase_confidence",
            "hormonal_contraceptive_user", "heat_index_max_F", "heatwave_flag_absolute",
            "lag3_T_max_C", "resting_HR_bpm", "RMSSD_ms", "sleep_efficiency_pct",
            "wrist_skin_temp_dev_C", "age_years", "age_group", "bmi", "parity",
            "ac_access", "occupation_outdoor", "housing_urban_heat_island_pct",
            "cohort_label",
        ]:
            assert col in df.columns, f"missing {col}"

    def test_multiple_cycles_per_participant(self, weather, cities):
        cfg = CohortConfig(n_participants=6, window_days=84, seed=2)
        df = generate_cohort(weather, cities, config=cfg)
        # 84 days / ~28-day cycle => at least 2 menstrual onsets for most people.
        onsets = df[df.cycle_day == 1].groupby("participant_id").size()
        assert onsets.median() >= 2

    def test_hc_and_confidence_ranges(self, weather, cities):
        cfg = CohortConfig(n_participants=40, window_days=56, hc_fraction=0.25, seed=3)
        df = generate_cohort(weather, cities, config=cfg)
        frac_hc = df.groupby("participant_id")["hormonal_contraceptive_user"].first().mean()
        assert 0.05 < frac_hc < 0.55
        assert set(df["phase_confidence"].unique()) <= {1.0, 0.7, 0.3}

    def test_reproducible(self, weather, cities):
        cfg = CohortConfig(n_participants=8, window_days=56, seed=7)
        a = generate_cohort(weather, cities, config=cfg)
        b = generate_cohort(weather, cities, config=cfg)
        pd.testing.assert_frame_equal(a, b)


class TestValidityControls:
    """The load-bearing property: the injected effect is recoverable, and the
    controls (null cohort, HC subgroup) show nothing."""

    def test_recovery_null_and_hc(self, weather, cities):
        cfg_pos = CohortConfig(n_participants=160, window_days=84, seed=11, inject_effect=True)
        cfg_null = CohortConfig(n_participants=160, window_days=84, seed=12, inject_effect=False)
        pos = generate_cohort(weather, cities, config=cfg_pos)
        null = generate_cohort(weather, cities, config=cfg_null)

        results = run_all(pos, null, outcome="resting_HR_bpm")
        rec, rec_ok = results["recovery"]
        nul, nul_ok = results["null"]
        hc, hc_ok = results["hc_subgroup"]

        assert rec_ok, f"recovery failed: {rec}"
        assert rec.coef > 0, f"recovered wrong sign: {rec}"
        assert nul_ok, f"null cohort should show no effect: {nul}"
        assert hc_ok, f"HC subgroup should show no effect: {hc}"
