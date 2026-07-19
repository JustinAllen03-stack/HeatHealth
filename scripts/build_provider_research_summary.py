#!/usr/bin/env python
"""Write a metadata-only provider research summary from a private daily table."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from heatcycle.stakeholder_pipelines import provider_research_summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/private/derived/mcphases_daily.csv")
    parser.add_argument("--provenance", default="mcPHASES controlled-access research data")
    parser.add_argument("--out", default="outputs/provider_research_summary.json")
    args = parser.parse_args()
    summary = provider_research_summary(pd.read_csv(args.input), args.provenance)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"Wrote metadata-only provider summary: {out}")


if __name__ == "__main__":
    main()
