#!/usr/bin/env python
"""Regenerate the synthetic cohorts from the input layers.

Usage:
    python scripts/build_cohort.py --n 300

Reads real weather + BRFSS inputs, writes cohort_positive/null to data/processed.
"""
from __future__ import annotations

import argparse
import os

import pandas as pd

from heatcycle.cohort import CohortConfig, generate_cohort


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300, help="participants per cohort")
    ap.add_argument("--weather", default="data/raw/weather_daily_flagged.parquet")
    ap.add_argument("--cities", default="data/raw/cities.csv")
    ap.add_argument("--brfss", default="data/raw/cdc_cohort_covariates_female.csv")
    ap.add_argument("--outdir", default="data/processed")
    ap.add_argument("--csv", action="store_true", help="also write CSV copies")
    args = ap.parse_args()

    weather = pd.read_parquet(args.weather)
    cities = pd.read_csv(args.cities)
    brfss = pd.read_csv(args.brfss) if os.path.exists(args.brfss) else None

    os.makedirs(args.outdir, exist_ok=True)
    for name, inject, seed in [("cohort_positive", True, 101), ("cohort_null", False, 202)]:
        df = generate_cohort(
            weather, cities, brfss,
            CohortConfig(n_participants=args.n, seed=seed, inject_effect=inject),
        )
        df.to_parquet(f"{args.outdir}/{name}.parquet", index=False)
        if args.csv:
            df.to_csv(f"{args.outdir}/{name}.csv", index=False)
        print(f"wrote {args.outdir}/{name}.parquet  ({df.shape[0]} rows, {df.shape[1]} cols)")


if __name__ == "__main__":
    main()
