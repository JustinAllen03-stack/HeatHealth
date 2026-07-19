"""Build a controlled, standardized daily table from approved research data.

Raw mcPHASES files are restricted data. This module reads only the source
columns explicitly selected in a reviewed mapping file and writes derived rows
only to an ignored ``data/private`` destination. It deliberately does not add
weather, infer locations, or make clinical labels.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


class MappingError(ValueError):
    """Raised when a research-data mapping is incomplete or unsafe."""


def load_mapping(path: str | Path) -> dict:
    mapping = json.loads(Path(path).read_text())
    if not mapping.get("tables"):
        raise MappingError("Mapping needs at least one daily table.")
    return mapping


def _read_mapped_table(root: Path, spec: dict) -> pd.DataFrame:
    required = {"path", "id_column", "day_column", "fields"}
    missing = required - set(spec)
    if missing:
        raise MappingError(f"Table mapping missing keys: {sorted(missing)}")
    if any(str(value).startswith("REPLACE_") for value in [spec["path"], spec["id_column"], spec["day_column"]]):
        raise MappingError("Replace template table path and join-column placeholders after reviewing the data dictionary.")
    if not spec["fields"]:
        raise MappingError(f"No output fields mapped for {spec['path']}.")
    if any(str(value).startswith("REPLACE_") for value in spec["fields"].values()):
        raise MappingError(f"Replace field placeholders for {spec['path']}.")

    source = root / spec["path"]
    if not source.exists():
        raise FileNotFoundError(f"Mapped source table does not exist: {source}")
    delimiter = "\t" if source.suffix.lower() == ".tsv" else ","
    source_columns = [spec["id_column"], spec["day_column"], *spec["fields"].values()]
    try:
        table = pd.read_csv(source, sep=delimiter, usecols=source_columns)
    except ValueError as exc:
        raise MappingError(f"Mapped columns not found in {spec['path']}: {exc}") from exc
    table = table.rename(columns={
        spec["id_column"]: "participant_id",
        spec["day_column"]: "day_in_study",
        **{source_name: target_name for target_name, source_name in spec["fields"].items()},
    })
    table["participant_id"] = table["participant_id"].astype(str)
    table["day_in_study"] = pd.to_numeric(table["day_in_study"], errors="raise").astype(int)
    if table.duplicated(["participant_id", "day_in_study"]).any():
        raise MappingError(
            f"{spec['path']} has duplicate participant/day rows. Aggregate it explicitly before joining; "
            "the pipeline will not silently choose a measurement."
        )
    return table


def build_standardized_daily_table(root: str | Path, mapping: dict) -> pd.DataFrame:
    """Join reviewed source tables on de-identified participant/day keys."""
    base_path = Path(root)
    table_specs = mapping.get("tables", [])
    result: pd.DataFrame | None = None
    seen_fields = {"participant_id", "day_in_study"}
    for spec in table_specs:
        table = _read_mapped_table(base_path, spec)
        duplicate_fields = (set(table.columns) - {"participant_id", "day_in_study"}) & seen_fields
        if duplicate_fields:
            raise MappingError(f"Output fields are mapped more than once: {sorted(duplicate_fields)}")
        result = table if result is None else result.merge(table, on=["participant_id", "day_in_study"], how="outer", validate="one_to_one")
        seen_fields.update(table.columns)
    if result is None:
        raise MappingError("No tables were loaded.")
    return result.sort_values(["participant_id", "day_in_study"]).reset_index(drop=True)


def private_table_report(table: pd.DataFrame, mapping_version: str | None = None) -> dict:
    """Return schema and completeness metadata without participant-level values."""
    return {
        "purpose": "Schema/coverage metadata only; participant values intentionally omitted.",
        "mapping_version": mapping_version,
        "rows": int(len(table)),
        "participants": int(table["participant_id"].nunique()),
        "day_in_study_range": [int(table["day_in_study"].min()), int(table["day_in_study"].max())],
        "columns": list(table.columns),
        "missing_by_column": {name: int(value) for name, value in table.isna().sum().items()},
    }
