"""Privacy-conscious research summaries for providers and public-health teams.

These are infrastructure utilities, not clinical decision support or public risk
scores. Provider output is cohort/data-quality metadata. Public-health output is
descriptive region/date aggregation with small-cell suppression. Neither output
contains participant identifiers or diagnostic recommendations.
"""

from __future__ import annotations

import pandas as pd

from heatcycle.ml_baseline import DEFAULT_OUTCOMES


def provider_research_summary(table: pd.DataFrame, provenance: str) -> dict:
    """Summarize a de-identified research cohort without exposing patient rows."""
    required = {"participant_id", "day_in_study"}
    missing = required - set(table.columns)
    if missing:
        raise ValueError(f"Provider research table missing: {sorted(missing)}")
    signals = [column for column in DEFAULT_OUTCOMES if column in table.columns]
    if not signals:
        raise ValueError("Provider research table needs at least one supported wearable signal.")
    days = table.groupby("participant_id")["day_in_study"].nunique()
    return {
        "purpose": "De-identified research cohort monitoring; not clinical decision support.",
        "provenance": provenance,
        "participants": int(table["participant_id"].nunique()),
        "rows": int(len(table)),
        "study_days_per_participant": {
            "minimum": int(days.min()), "median": float(days.median()), "maximum": int(days.max()),
        },
        "available_wearable_signals": signals,
        "missing_by_signal": {signal: int(table[signal].isna().sum()) for signal in signals},
        "guardrails": [
            "No patient-level rows or identifiers are emitted.",
            "No diagnosis, triage, treatment, or patient-specific recommendation is emitted.",
            "A real clinician workflow requires governance, clinical validation, and an approved access environment.",
        ],
    }


def public_health_aggregate(
    table: pd.DataFrame,
    region_column: str = "region",
    date_column: str = "date",
    heat_column: str = "heat_z",
    min_group_size: int = 11,
) -> tuple[pd.DataFrame, dict]:
    """Produce small-cell-suppressed region/date descriptive aggregates.

    ``min_group_size`` is a product guardrail, not a complete privacy guarantee.
    Re-identification-risk review remains required before any public release.
    """
    if min_group_size < 2:
        raise ValueError("min_group_size must be at least 2.")
    required = {"participant_id", region_column, date_column, heat_column}
    missing = required - set(table.columns)
    if missing:
        raise ValueError(f"Government aggregate input missing: {sorted(missing)}")
    data = table.copy()
    data[date_column] = pd.to_datetime(data[date_column], errors="raise").dt.date.astype(str)
    signals = [column for column in DEFAULT_OUTCOMES if column in data.columns]
    grouped = data.groupby([region_column, date_column], dropna=False)
    aggregate = grouped.agg(
        participant_count=("participant_id", "nunique"),
        mean_relative_heat=(heat_column, "mean"),
        high_relative_heat_rows=(heat_column, lambda values: int((values >= 1.5).sum())),
    ).reset_index()
    for signal in signals:
        aggregate[f"mean_{signal}"] = grouped[signal].mean().to_numpy()
    suppressed = aggregate[aggregate["participant_count"] < min_group_size]
    released = aggregate[aggregate["participant_count"] >= min_group_size].copy()
    if "participant_id" in released.columns:
        raise RuntimeError("Participant IDs must never appear in released aggregates.")
    report = {
        "purpose": "Descriptive, small-cell-suppressed public-health research aggregate; not an individual risk score.",
        "region_column": region_column,
        "date_column": date_column,
        "heat_column": heat_column,
        "minimum_group_size": min_group_size,
        "groups_released": int(len(released)),
        "groups_suppressed": int(len(suppressed)),
        "available_aggregate_signals": signals,
        "guardrails": [
            "Participant identifiers are excluded from output.",
            "Small groups are suppressed before export.",
            "Privacy/re-identification review is required before public dissemination.",
            "This does not establish population prevalence, causality, or medical risk.",
        ],
    }
    return released, report
