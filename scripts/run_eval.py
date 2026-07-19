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
import os
import sys
import warnings
from pathlib import Path

# The mixed-effects null controls are so tight that statsmodels emits a benign
# "Random effects covariance is singular" note. It is expected, documented in the
# datasheet, and noise on a live demo — silence it so the table reads clean.
warnings.filterwarnings("ignore")

import pandas as pd

from heatcycle.validity import run_all


# --- terminal color (auto-disabled when piped, or with NO_COLOR) -------------
_COLOR = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


def _c(text: str, code: str) -> str:
    return f"\033[{code}m{text}\033[0m" if _COLOR else text


def bold(t: str) -> str:
    return _c(t, "1")


def dim(t: str) -> str:
    return _c(t, "2")


def verdict(ok: bool) -> str:
    """Colorized PASS / FAIL for the console (green / bold amber)."""
    return _c("PASS", "32") if ok else _c("FAIL", "1;33")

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

    print()
    print(bold("  HeatCycle benchmark — validity report"))
    print(dim(f"  positive: {args.positive}"))
    print(dim(f"  null:     {args.null}"))
    print()
    print(dim("  recovery = finds the hidden effect   ·   "
              "null = finds nothing when there's nothing   ·   "
              "hc = negative control"))
    print()
    print("  " + dim(f"{'outcome':24s} {'recovery (truth)':>20s} {'null':>14s} {'hc':>14s}"))
    print("  " + dim("─" * 74))
    for o, gt, rec, ro, nul, no, hc, ho in rows:
        # draw the eye to the one documented FAIL: amber coef + amber verdict
        nul_coef = f"{nul.coef:+.3f}"
        nul_cell = f"{(nul_coef if no else _c(nul_coef, '1;33'))} {verdict(no)}"
        line = (f"  {o:24s} {rec.coef:+7.3f}({gt:+.2f}) {verdict(ro)}  "
                f"{nul_cell}  {hc.coef:+.3f} {verdict(ho)}")
        print(line)
    print("  " + dim("─" * 74))

    canonical_ok = next(
        ro and no and ho for o, gt, rec, ro, nul, no, hc, ho in rows if o == CANONICAL
    )
    mark = _c("✓", "32") if canonical_ok else _c("✗", "1;31")
    print()
    print(f"  {mark} canonical outcome ({bold(CANONICAL)}) passes all three: "
          f"{_c(str(canonical_ok), '32' if canonical_ok else '1;31')}")
    print()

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
