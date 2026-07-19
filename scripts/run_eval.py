#!/usr/bin/env python
"""Run the benchmark's validity suite and write a report.

Usage:
    python scripts/run_eval.py                # uses data/processed/*.parquet
    python scripts/run_eval.py --out eval_report.md

Prints a table and (optionally) writes Markdown. Exit code is non-zero if the
canonical outcome (resting_HR_bpm) fails any of the three tests.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from heatcycle.validity import run_all

TRUTH = {
    "resting_HR_bpm": +1.8,
    "RMSSD_ms": -2.5,
    "sleep_efficiency_pct": -1.2,
    "wrist_skin_temp_dev_C": +0.10,
}
CANONICAL = "resting_HR_bpm"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--positive", default="data/processed/cohort_positive.parquet")
    ap.add_argument("--null", default="data/processed/cohort_null.parquet")
    ap.add_argument("--out", default=None, help="optional Markdown report path")
    args = ap.parse_args()

    pos = pd.read_parquet(args.positive)
    null = pd.read_parquet(args.null)

    rows = []
    for outcome, gt in TRUTH.items():
        res = run_all(pos, null, outcome=outcome, expected_sign=int(gt / abs(gt)))
        rec, rec_ok = res["recovery"]
        nul, nul_ok = res["null"]
        hc, hc_ok = res["hc_subgroup"]
        rows.append((outcome, gt, rec, rec_ok, nul, nul_ok, hc, hc_ok))

    def fmt(ok: bool) -> str:
        return "PASS" if ok else "FAIL"

    print(f"\nHeatCycle benchmark — validity report")
    print(f"positive: {args.positive}  null: {args.null}\n")
    print(f"{'outcome':24s} {'recovery(truth)':>20s} {'null':>16s} {'hc':>16s}")
    for o, gt, rec, ro, nul, no, hc, ho in rows:
        print(f"{o:24s} {rec.coef:+7.3f}({gt:+.2f}) {fmt(ro):>4s}  "
              f"{nul.coef:+.3f} {fmt(no):>4s}  {hc.coef:+.3f} {fmt(ho):>4s}")

    canonical_ok = next(
        ro and no and ho for o, gt, rec, ro, nul, no, hc, ho in rows if o == CANONICAL
    )
    print(f"\ncanonical outcome ({CANONICAL}) passes all three: {canonical_ok}")

    if args.out:
        lines = ["# HeatCycle benchmark — validity report", "",
                 "| Outcome | Recovery (truth) | Null | HC subgroup |",
                 "|---|---|---|---|"]
        for o, gt, rec, ro, nul, no, hc, ho in rows:
            lines.append(
                f"| `{o}` | {rec.coef:+.3f} ({gt:+.2f}) {fmt(ro)} | "
                f"{nul.coef:+.3f} {fmt(no)} | {hc.coef:+.3f} {fmt(ho)} |"
            )
        Path(args.out).write_text("\n".join(lines) + "\n")
        print(f"wrote {args.out}")

    return 0 if canonical_ok else 1


if __name__ == "__main__":
    sys.exit(main())
