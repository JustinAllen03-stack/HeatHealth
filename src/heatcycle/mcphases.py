"""Controlled-access readiness checks for the mcPHASES research dataset.

This module never downloads data and never copies participant-level values into
reports. It inventories filenames and column names only, allowing the research
team to inspect a legitimately accessed mcPHASES download before writing a
versioned, study-specific preprocessing map.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import csv


@dataclass
class TableInventory:
    relative_path: str
    suffix: str
    columns: list[str]
    has_participant_id: bool
    has_day_in_study: bool


def inventory_download(root: str | Path) -> dict:
    """Return a safe metadata-only inventory of a controlled-access download."""
    base = Path(root)
    if not base.exists():
        raise FileNotFoundError(
            f"mcPHASES directory not found: {base}. Download it only after accepting "
            "the PhysioNet data use agreement, then place it outside version control."
        )
    if not base.is_dir():
        raise NotADirectoryError(f"mcPHASES path is not a directory: {base}")

    tables: list[TableInventory] = []
    for path in sorted(base.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".csv", ".tsv"}:
            continue
        delimiter = "\t" if path.suffix.lower() == ".tsv" else ","
        with path.open(newline="", encoding="utf-8-sig") as handle:
            columns = next(csv.reader(handle, delimiter=delimiter), [])
        normalized = {column.strip().lower() for column in columns}
        tables.append(TableInventory(
            relative_path=str(path.relative_to(base)), suffix=path.suffix.lower(), columns=columns,
            has_participant_id="id" in normalized,
            has_day_in_study="day_in_study" in normalized,
        ))
    return {
        "dataset": "mcPHASES",
        "access_mode": "PhysioNet restricted access; data values intentionally omitted",
        "root": str(base),
        "table_count": len(tables),
        "tables": [asdict(table) for table in tables],
        "joinable_daily_tables": [
            table.relative_path for table in tables
            if table.has_participant_id and table.has_day_in_study
        ],
        "next_step": (
            "Review this metadata inventory with the data dictionary, then define a "
            "versioned preprocessing map. Do not commit raw data or IDs to Git."
        ),
    }
