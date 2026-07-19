#!/usr/bin/env python
"""Create an ignored, standardized daily research table from mcPHASES files."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from heatcycle.research_table import build_standardized_daily_table, load_mapping, private_table_report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="data/private/mcphases")
    parser.add_argument("--mapping", default="config/mcphases_mapping.template.json")
    parser.add_argument("--out", default="data/private/derived/mcphases_daily.csv")
    parser.add_argument("--report", default="outputs/mcphases_daily_schema.json")
    args = parser.parse_args()

    out = Path(args.out).resolve()
    private_root = Path("data/private").resolve()
    if private_root not in out.parents:
        raise SystemExit("Derived participant-level data must be written inside data/private/.")
    mapping = load_mapping(args.mapping)
    daily = build_standardized_daily_table(args.root, mapping)
    out.parent.mkdir(parents=True, exist_ok=True)
    daily.to_csv(out, index=False)

    report = private_table_report(daily, mapping.get("mapping_version"))
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Wrote private daily table: {out}")
    print(f"Wrote metadata-only report: {report_path}")


if __name__ == "__main__":
    main()
