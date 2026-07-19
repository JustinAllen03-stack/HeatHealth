import pandas as pd

from heatcycle.ml_baseline import DEFAULT_OUTCOMES, MultiOutcomeHeatRegressor
from heatcycle.patient_prototype import build_research_report


def _cohort(days: int = 8) -> pd.DataFrame:
    rows = []
    for participant, shift in [("P0000", 0.0), ("P0001", 3.0)]:
        for day in range(1, days + 1):
            row = {
                "participant_id": participant, "date": f"2025-07-{day:02d}", "day_in_study": day,
                "city": "Demo_City", "phase": "luteal" if day % 2 else "follicular",
                "heat_z": 0.2 * day, "T_max_C": 28 + day,
                "heatwave_flag_absolute": 0, "age_years": 30, "bmi": 25,
                "hormonal_contraceptive_user": 0,
            }
            for index, outcome in enumerate(DEFAULT_OUTCOMES):
                row[outcome] = shift + day + index
            rows.append(row)
    return pd.DataFrame(rows)


def test_research_report_is_ready_after_calibration() -> None:
    cohort = _cohort()
    model = MultiOutcomeHeatRegressor().fit(cohort[cohort.participant_id == "P0001"])
    report = build_research_report(model, cohort[cohort.participant_id == "P0000"], calibration_days=7)
    assert report["status"] == "research_demo_ready"
    assert report["data_status"].startswith("Synthetic")
    assert set(report["wearable_trends"]) == set(DEFAULT_OUTCOMES)
    assert "not for diagnosis" in report["clinical_status"].lower()


def test_research_report_requires_prior_history() -> None:
    cohort = _cohort(days=6)
    model = MultiOutcomeHeatRegressor().fit(cohort[cohort.participant_id == "P0001"])
    report = build_research_report(model, cohort[cohort.participant_id == "P0000"], calibration_days=7)
    assert report["status"] == "needs_more_history"
