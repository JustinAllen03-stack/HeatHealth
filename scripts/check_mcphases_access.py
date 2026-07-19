#!/usr/bin/env python
"""Create a metadata-only inventory of a properly authorized mcPHASES download."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from heatcycle.mcphases import inventory_download


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="data/private/mcphases")
    parser.add_argument("--out", default="outputs/mcphases_inventory.json")
    args = parser.parse_args()
    inventory = inventory_download(args.root)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(inventory, indent=2) + "\n")
    print(f"Found {inventory['table_count']} CSV/TSV tables")
    print(f"Daily join candidates: {len(inventory['joinable_daily_tables'])}")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
