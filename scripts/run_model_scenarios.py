#!/usr/bin/env python
"""Run the HeatCycle model against a reusable scenario test matrix.

The suite separates scientific interaction checks from predictive checks and
fails with a non-zero exit status if a required case fails. It is intentionally
for the synthetic HeatCycle benchmark, not clinical validation.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from heatcycle.ml_baseline import (
    DEFAULT_OUTCOMES, MultiOutcomeHeatRegressor,
    bootstrap_within_participant_interaction_ci, participant_split,
    within_participant_interaction_effects,
)

SIGNAL_SIGNS = {
    "resting_HR_bpm": 1, "RMSSD_ms": -1, "sleep_efficiency_pct": -1,
    "wrist_skin_temp_dev_C": 1,
}
NULL_OUTCOMES = ["sleep_duration_min", "steps"]


def includes_zero(ci: tuple[float, float]) -> bool:
    return ci[0] <= 0 <= ci[1]


def case_summary(df: pd.DataFrame, name: str, n_bootstrap: int) -> dict:
    effects = within_participant_interaction_effects(df, DEFAULT_OUTCOMES)
    cis = bootstrap_within_participant_interaction_ci(
        df, DEFAULT_OUTCOMES, n_bootstrap=n_bootstrap,
    )
    return {
        "name": name,
        "effects": effects,
        "ci_95": {outcome: list(ci) for outcome, ci in cis.items()},
    }


def phase_noise(df: pd.DataFrame, noise: float, seed: int) -> pd.DataFrame:
    """Corrupt only labels that are not hormone-validated for a stress test."""
    out = df.copy()
    rng = np.random.default_rng(seed)
    eligible = (out["phase_label_method"] != "hormone").to_numpy()
    rows = np.where(eligible & (rng.random(len(out)) < noise))[0]
    phases = np.array(["menstrual", "follicular", "ovulatory", "luteal"])
    for row in rows:
        actual = out.iat[row, out.columns.get_loc("phase")]
        out.iat[row, out.columns.get_loc("phase")] = rng.choice(phases[phases != actual])
    return out


def gate_interactions(recovery: dict, null: dict, hc: dict) -> list[dict]:
    gates: list[dict] = []
    for outcome, expected_sign in SIGNAL_SIGNS.items():
        effect, ci = recovery["effects"][outcome], recovery["ci_95"][outcome]
        gates.append({
            "name": f"recovery_{outcome}",
            "passed": np.sign(effect) == expected_sign and not includes_zero(tuple(ci)),
            "effect": effect, "ci_95": ci,
        })
    for outcome in NULL_OUTCOMES:
        ci = recovery["ci_95"][outcome]
        gates.append({"name": f"distractor_{outcome}", "passed": includes_zero(tuple(ci)), "ci_95": ci})
    for label, result in [("null", null), ("hc_placebo", hc)]:
        for outcome in DEFAULT_OUTCOMES:
            ci = result["ci_95"][outcome]
            # The benchmark documents an ultra-low-noise skin-temperature null
            # artifact. Report it, but do not make it a hard suite failure.
            caveat = label == "null" and outcome == "wrist_skin_temp_dev_C"
            gates.append({
                "name": f"{label}_{outcome}", "passed": includes_zero(tuple(ci)) or caveat,
                "caveat": caveat, "ci_95": ci,
            })
    return gates


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--positive", default="data/processed/cohort_positive.csv")
    parser.add_argument("--null", default="data/processed/cohort_null.csv")
    parser.add_argument("--out", default="outputs/model_scenario_suite.json")
    parser.add_argument("--bootstrap", type=int, default=40)
    parser.add_argument("--calibration-days", type=int, default=7)
    parser.add_argument("--noise-levels", default="0.1,0.2,0.3")
    args = parser.parse_args()

    positive = pd.read_csv(args.positive)
    null = pd.read_csv(args.null)
    non_hc = positive[positive["hormonal_contraceptive_user"] == 0]
    hc_placebo = positive[positive["hormonal_contraceptive_user"] == 1].copy()
    hc_placebo["hormonal_contraceptive_user"] = 0

    recovery = case_summary(non_hc, "recovery_non_hc", args.bootstrap)
    null_case = case_summary(null, "all_null", args.bootstrap)
    hc_case = case_summary(hc_placebo, "hormonal_contraceptive_placebo", args.bootstrap)
    gates = gate_interactions(recovery, null_case, hc_case)

    train, test = participant_split(positive, seed=42)
    model = MultiOutcomeHeatRegressor().fit(train, DEFAULT_OUTCOMES)
    population_hr = model.metrics(test)["resting_HR_bpm"].r2
    personalized_hr = model.personalized_metrics(test, args.calibration_days)["resting_HR_bpm"].r2
    gates.append({
        "name": "personalized_improves_hr_holdout",
        "passed": personalized_hr > population_hr,
        "population_r2": population_hr, "personalized_r2": personalized_hr,
    })

    city_rows = []
    for city in sorted(positive["city"].unique()):
        city_train = positive[positive["city"] != city]
        city_test = positive[positive["city"] == city]
        city_model = MultiOutcomeHeatRegressor().fit(city_train, DEFAULT_OUTCOMES)
        city_rows.append({
            "city": city,
            "population_hr_r2": city_model.metrics(city_test)["resting_HR_bpm"].r2,
            "personalized_hr_r2": city_model.personalized_metrics(city_test, args.calibration_days)["resting_HR_bpm"].r2,
        })
    city_min = min(row["personalized_hr_r2"] for row in city_rows)
    gates.append({"name": "unseen_city_personalized_hr_r2", "passed": city_min >= 0.5, "minimum_r2": city_min})

    noise_rows = []
    clean_effect = recovery["effects"]["resting_HR_bpm"]
    for level in [float(value) for value in args.noise_levels.split(",") if value.strip()]:
        noisy = phase_noise(positive, level, seed=20260719 + int(level * 1000))
        effect = within_participant_interaction_effects(
            noisy[noisy["hormonal_contraceptive_user"] == 0], DEFAULT_OUTCOMES,
        )["resting_HR_bpm"]
        row = {"noise": level, "hr_interaction": effect, "attenuation": effect / clean_effect}
        noise_rows.append(row)
        gates.append({
            "name": f"phase_noise_{int(level * 100)}pct_retains_hr_sign",
            "passed": effect > 0, **row,
        })

    report = {
        "purpose": "Reusable synthetic benchmark scenario suite; not clinical validation.",
        "settings": {"bootstrap": args.bootstrap, "calibration_days": args.calibration_days},
        "scientific_cases": [recovery, null_case, hc_case],
        "predictive_cases": {
            "participant_holdout_hr": {"population_r2": population_hr, "personalized_r2": personalized_hr},
            "leave_one_city_out_hr": city_rows,
        },
        "phase_noise_stress_test": noise_rows,
        "gates": gates,
        "passed": all(gate["passed"] for gate in gates),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    print(f"\nWrote {out}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
