#!/usr/bin/env python
"""Train and privately evaluate the mcPHASES wearable-history phase model."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from heatcycle.mcphases_model import PhaseTransitionModel, WearablePhaseClassifier, build_mcphases_wearable_table, make_prior_history_features, participant_split, private_validation_report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="data/private/mcphases")
    parser.add_argument("--out", default="data/private/derived/mcphases_phase_model_validation.json")
    parser.add_argument("--min-history-days", type=int, default=7)
    args = parser.parse_args()
    out, private_root = Path(args.out).resolve(), Path("data/private").resolve()
    if private_root not in out.parents:
        raise SystemExit("Real-data validation output must stay under data/private/.")
    daily = make_prior_history_features(build_mcphases_wearable_table(args.root), args.min_history_days)
    train, test = participant_split(daily)
    wearable_model = WearablePhaseClassifier().fit(train)
    temporal_model = PhaseTransitionModel().fit(train)
    report = private_validation_report(train, test, wearable_model, temporal_model)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    print(f"\nWrote private aggregate validation report: {out}")


if __name__ == "__main__":
    main()
