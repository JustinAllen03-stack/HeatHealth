#!/usr/bin/env python
"""Generate a static patient-facing research-demo page from the synthetic cohort."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from heatcycle.ml_baseline import DEFAULT_OUTCOMES, MultiOutcomeHeatRegressor
from heatcycle.patient_prototype import build_research_report, write_report_files


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cohort", default="data/processed/cohort_positive.csv")
    parser.add_argument("--participant", default="P0000")
    parser.add_argument("--outdir", default="outputs/patient_demo")
    parser.add_argument("--calibration-days", type=int, default=7)
    args = parser.parse_args()

    cohort = pd.read_csv(args.cohort)
    patient = cohort[cohort["participant_id"] == args.participant].copy()
    if patient.empty:
        raise SystemExit(f"No participant {args.participant!r} in {args.cohort}")
    train = cohort[cohort["participant_id"] != args.participant]
    model = MultiOutcomeHeatRegressor().fit(train, DEFAULT_OUTCOMES)
    report = build_research_report(model, patient, args.calibration_days)

    outdir = Path(args.outdir)
    write_report_files(report, outdir / f"{args.participant}_research_view.html", outdir / f"{args.participant}_research_view.json")
    print(f"Wrote {outdir / f'{args.participant}_research_view.html'}")
    print(f"Wrote {outdir / f'{args.participant}_research_view.json'}")


if __name__ == "__main__":
    main()
