import pandas as pd

from heatcycle.research_table import build_standardized_daily_table, private_table_report


def test_builds_joined_daily_table_and_metadata_only_report(tmp_path) -> None:
    (tmp_path / "wearable.csv").write_text("id,day,hr\nA,1,61\nA,2,62\n")
    (tmp_path / "sleep.csv").write_text("id,day,efficiency\nA,1,91\nA,2,89\n")
    mapping = {"mapping_version": "test", "tables": [
        {"path": "wearable.csv", "id_column": "id", "day_column": "day", "fields": {"resting_HR_bpm": "hr"}},
        {"path": "sleep.csv", "id_column": "id", "day_column": "day", "fields": {"sleep_efficiency_pct": "efficiency"}},
    ]}
    daily = build_standardized_daily_table(tmp_path, mapping)
    assert list(daily.columns) == ["participant_id", "day_in_study", "resting_HR_bpm", "sleep_efficiency_pct"]
    report = private_table_report(daily, "test")
    assert report["rows"] == 2
    assert "A" not in str(report)
    assert "61" not in str(report)
