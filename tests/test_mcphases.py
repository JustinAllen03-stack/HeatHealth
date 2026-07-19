import json

from heatcycle.mcphases import inventory_download


def test_inventory_exposes_schema_not_values(tmp_path) -> None:
    root = tmp_path / "mcphases"
    root.mkdir()
    (root / "daily.csv").write_text("id,day_in_study,heart_rate\nA001,1,60\n")
    report = inventory_download(root)
    assert report["table_count"] == 1
    assert report["joinable_daily_tables"] == ["daily.csv"]
    serialized = json.dumps(report)
    assert "A001" not in serialized
    assert "60" not in serialized
