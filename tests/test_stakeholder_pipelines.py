import pandas as pd

from heatcycle.stakeholder_pipelines import provider_research_summary, public_health_aggregate


def _rows(n: int = 11) -> pd.DataFrame:
    return pd.DataFrame({
        "participant_id": [f"P{i:03d}" for i in range(n)],
        "day_in_study": [1] * n,
        "region": ["Demo Region"] * n,
        "date": ["2025-07-01"] * n,
        "heat_z": [1.6] * n,
        "resting_HR_bpm": [60 + i for i in range(n)],
    })


def test_provider_summary_contains_no_participant_rows() -> None:
    summary = provider_research_summary(_rows(), "test")
    assert summary["participants"] == 11
    assert "P000" not in str(summary)
    assert "resting_HR_bpm" in summary["available_wearable_signals"]


def test_public_health_aggregate_suppresses_small_groups_and_ids() -> None:
    aggregate, report = public_health_aggregate(_rows(), min_group_size=11)
    assert len(aggregate) == 1
    assert "participant_id" not in aggregate.columns
    assert report["groups_released"] == 1
    _, suppressed_report = public_health_aggregate(_rows(10), min_group_size=11)
    assert suppressed_report["groups_suppressed"] == 1
