#!/usr/bin/env python
"""Build an ignored, small-cell-suppressed public-health research aggregate."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from heatcycle.stakeholder_pipelines import public_health_aggregate


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/private/derived/location_linked_daily.csv")
    parser.add_argument("--region-column", default="region")
    parser.add_argument("--date-column", default="date")
    parser.add_argument("--heat-column", default="heat_z")
    parser.add_argument("--min-group-size", type=int, default=11)
    parser.add_argument("--out", default="data/private/derived/public_health_aggregate.csv")
    parser.add_argument("--report", default="outputs/public_health_aggregate_report.json")
    args = parser.parse_args()

    out = Path(args.out).resolve()
    private_root = Path("data/private").resolve()
    if private_root not in out.parents:
        raise SystemExit("Aggregate output remains private until governance approves release.")
    aggregate, report = public_health_aggregate(
        pd.read_csv(args.input), args.region_column, args.date_column,
        args.heat_column, args.min_group_size,
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    aggregate.to_csv(out, index=False)
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Wrote private aggregate: {out}")
    print(f"Wrote aggregate governance report: {report_path}")


if __name__ == "__main__":
    main()
