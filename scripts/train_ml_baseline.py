#!/usr/bin/env python
"""Train and evaluate the interpretable ML baseline on HeatCycle CSV cohorts.

The script uses participant-disjoint evaluation and writes a portable JSON model.
It intentionally avoids clinical claims: this is a model-recovery benchmark on
simulated wearable outcomes.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from heatcycle.ml_baseline import (
    HeatLutealRegressor, bootstrap_interaction_ci, participant_split,
)


def interaction_summary(df: pd.DataFrame, outcome: str, label: str) -> dict:
    model = HeatLutealRegressor().fit(df, outcome)
    low, high = bootstrap_interaction_ci(df, outcome)
    return {
        "cohort": label,
        "interaction_effect": model.interaction_effect(),
        "ci_95": [low, high],
        "n_rows": int(len(df)),
        "n_participants": int(df["participant_id"].nunique()),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--positive", default="data/processed/cohort_positive.csv")
    parser.add_argument("--null", default="data/processed/cohort_null.csv")
    parser.add_argument("--outdir", default="outputs/ml_baseline")
    parser.add_argument("--outcome", default="resting_HR_bpm")
    args = parser.parse_args()

    positive = pd.read_csv(args.positive)
    null = pd.read_csv(args.null)
    train, test = participant_split(positive, seed=42)
    model = HeatLutealRegressor().fit(train, args.outcome)
    metrics = model.metrics(test, args.outcome)

    # The benchmark's validity controls, expressed as model coefficients.
    positive_non_hc = positive[positive["hormonal_contraceptive_user"] == 0]
    positive_hc = positive[positive["hormonal_contraceptive_user"] == 1].copy()
    # Active-luteal is identically zero for HC.  Set HC flag to zero to estimate
    # a conventional heat × luteal placebo coefficient within that subgroup.
    positive_hc["hormonal_contraceptive_user"] = 0
    checks = [
        interaction_summary(positive_non_hc, args.outcome, "positive_non_hc_recovery"),
        interaction_summary(null, args.outcome, "null_control"),
        interaction_summary(positive_hc, args.outcome, "hc_placebo_control"),
    ]

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    model.save(outdir / "heat_luteal_model.json", args.outcome)
    report = {
        "purpose": "Interpretable ML baseline for the synthetic HeatCycle benchmark.",
        "safety": "Synthetic benchmark only; not for clinical or individual use.",
        "outcome": args.outcome,
        "evaluation": {"split": "participant-disjoint 80/20", **metrics.__dict__},
        "held_out_interaction_effect": model.interaction_effect(),
        "validity_checks": checks,
        "ground_truth_recovery_target": 1.8 if args.outcome == "resting_HR_bpm" else None,
    }
    (outdir / "evaluation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    print(f"\nWrote {outdir / 'heat_luteal_model.json'}")
    print(f"Wrote {outdir / 'evaluation.json'}")


if __name__ == "__main__":
    main()
