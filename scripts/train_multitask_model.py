#!/usr/bin/env python
"""Train a multi-outcome HeatCycle model and run all benchmark test cases.

It treats the benchmark as an AI-model-recovery task: recover expected
heat-by-luteal signatures for four simulated wearable outcomes while avoiding
false signals in the two distractor outcomes and the two negative controls.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from heatcycle.ml_baseline import (
    DEFAULT_OUTCOMES, MultiOutcomeHeatRegressor,
    bootstrap_within_participant_interaction_ci, participant_split,
    within_participant_interaction_effects,
)

TRUTH = {
    "resting_HR_bpm": 1.8, "RMSSD_ms": -2.5, "sleep_efficiency_pct": -1.2,
    "wrist_skin_temp_dev_C": 0.10, "sleep_duration_min": 0.0, "steps": 0.0,
}


def control_table(df: pd.DataFrame, name: str) -> dict:
    effects = within_participant_interaction_effects(df, DEFAULT_OUTCOMES)
    cis = bootstrap_within_participant_interaction_ci(df, DEFAULT_OUTCOMES)
    return {
        "cohort": name,
        "outcomes": {
            outcome: {"effect": effects[outcome], "ci_95": list(cis[outcome])}
            for outcome in DEFAULT_OUTCOMES
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--positive", default="data/processed/cohort_positive.csv")
    parser.add_argument("--null", default="data/processed/cohort_null.csv")
    parser.add_argument("--outdir", default="outputs/multitask_model")
    args = parser.parse_args()

    positive = pd.read_csv(args.positive)
    null = pd.read_csv(args.null)
    train, test = participant_split(positive, seed=42)
    model = MultiOutcomeHeatRegressor().fit(train)

    positive_non_hc = positive[positive["hormonal_contraceptive_user"] == 0]
    hc_placebo = positive[positive["hormonal_contraceptive_user"] == 1].copy()
    hc_placebo["hormonal_contraceptive_user"] = 0
    report = {
        "purpose": "Multi-outcome, interpretable ML benchmark; not clinical use.",
        "safety": "All physiology outcomes are simulated.",
        "interaction_estimator": "participant fixed effects with participant-level bootstrap",
        "evaluation": {
            "split": "participant-disjoint 80/20",
            "metrics": {name: metric.__dict__ for name, metric in model.metrics(test).items()},
        },
        "ground_truth_interactions": TRUTH,
        "test_cases": [
            control_table(positive_non_hc, "recovery_non_hc"),
            control_table(null, "null_control"),
            control_table(hc_placebo, "hormonal_contraceptive_placebo"),
        ],
    }
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    model.save(outdir / "multitask_heat_model.json")
    (outdir / "multitask_evaluation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    print(f"\nWrote {outdir / 'multitask_heat_model.json'}")
    print(f"Wrote {outdir / 'multitask_evaluation.json'}")


if __name__ == "__main__":
    main()
