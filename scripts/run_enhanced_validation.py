#!/usr/bin/env python
"""Compare population and personalized HeatCycle prediction workflows.

The personalized workflow uses each participant's first seven observed days to
calibrate a stable wearable baseline, then evaluates only later days. This is a
strictly temporal evaluation; it does not use future outcomes to calibrate.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from heatcycle.ml_baseline import DEFAULT_OUTCOMES, MultiOutcomeHeatRegressor, participant_split


def as_dict(metrics: dict) -> dict:
    return {outcome: metric.__dict__ for outcome, metric in metrics.items()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--positive", default="data/processed/cohort_positive.csv")
    parser.add_argument("--out", default="outputs/enhanced_validation.json")
    parser.add_argument("--calibration-days", type=int, default=7)
    args = parser.parse_args()

    data = pd.read_csv(args.positive)
    train, test = participant_split(data, seed=42)
    model = MultiOutcomeHeatRegressor().fit(train, DEFAULT_OUTCOMES)
    report = {
        "safety": "Synthetic benchmark only; not for clinical or individual use.",
        "calibration_policy": (
            f"Use days 1-{args.calibration_days} only to estimate a personal baseline; "
            "score predictions on all later days."
        ),
        "participant_holdout": {
            "population_model": as_dict(model.metrics(test)),
            "personalized_after_baseline": as_dict(model.personalized_metrics(test, args.calibration_days)),
        },
        "leave_one_city_out_hr": [],
    }
    for city in sorted(data["city"].unique()):
        city_train, city_test = data[data["city"] != city], data[data["city"] == city]
        city_model = MultiOutcomeHeatRegressor().fit(city_train, DEFAULT_OUTCOMES)
        report["leave_one_city_out_hr"].append({
            "city": city,
            "population_r2": city_model.metrics(city_test)["resting_HR_bpm"].r2,
            "personalized_r2": city_model.personalized_metrics(city_test, args.calibration_days)["resting_HR_bpm"].r2,
        })
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    print(f"\nWrote {out}")


if __name__ == "__main__":
    main()
