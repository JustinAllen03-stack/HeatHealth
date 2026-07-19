"""Safe, patient-facing *research prototype* views for the HeatCycle benchmark.

The functions in this module intentionally display observations and model
deviations from a personal wearable baseline. They do not diagnose, triage,
score disease risk, or prescribe actions. The included cohort is synthetic, so
every generated view is labelled as a demonstration only.
"""

from __future__ import annotations

from html import escape
import json
from pathlib import Path

import numpy as np
import pandas as pd

from heatcycle.ml_baseline import DEFAULT_OUTCOMES, MultiOutcomeHeatRegressor


REQUIRED_COLUMNS = {
    "participant_id", "date", "day_in_study", "city", "phase", "heat_z",
    "T_max_C", "heatwave_flag_absolute", *DEFAULT_OUTCOMES,
}
DISPLAY_NAMES = {
    "resting_HR_bpm": "Resting heart rate (bpm)",
    "RMSSD_ms": "HRV / RMSSD (ms)",
    "sleep_efficiency_pct": "Sleep efficiency (%)",
    "wrist_skin_temp_dev_C": "Wrist skin temperature deviation (C)",
    "sleep_duration_min": "Sleep duration (min)",
    "steps": "Steps",
}


def heat_context(heat_z: float) -> str:
    """Describe relative city heat without inferring health risk."""
    if heat_z >= 1.5:
        return "Much warmer than this city’s usual study-day conditions"
    if heat_z >= 0.75:
        return "Warmer than this city’s usual study-day conditions"
    if heat_z <= -0.75:
        return "Cooler than this city’s usual study-day conditions"
    return "Near this city’s usual study-day conditions"


def _check_input(df: pd.DataFrame) -> None:
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing patient-prototype columns: {sorted(missing)}")


def build_research_report(
    model: MultiOutcomeHeatRegressor,
    patient_rows: pd.DataFrame,
    calibration_days: int = 7,
) -> dict:
    """Build a non-clinical trend report for one participant.

    Calibration uses only the first ``calibration_days`` of that person's
    wearable observations. The selected insight is the latest later day, so the
    report does not use future observations to establish their baseline.
    """
    _check_input(patient_rows)
    if patient_rows["participant_id"].nunique() != 1:
        raise ValueError("Provide rows for exactly one participant.")
    d = patient_rows.sort_values("day_in_study").copy()
    participant_id = str(d["participant_id"].iloc[0])
    calibration = d[d["day_in_study"] <= calibration_days]
    future = d[d["day_in_study"] > calibration_days]

    base = {
        "prototype": "HeatCycle patient-facing research prototype",
        "participant_id": participant_id,
        "data_status": "Synthetic benchmark data - not real patient data",
        "clinical_status": "Not a medical device; not for diagnosis, treatment, triage, or emergencies.",
        "safeguards": [
            "Shows model deviation from a prior personal wearable baseline, not a health-risk score.",
            "Does not make a disease, ovulation, pregnancy, menopause, or treatment claim.",
            "A real deployment requires consented data, clinical validation, privacy controls, and regulatory review.",
        ],
        "calibration": {
            "required_days": calibration_days,
            "observed_days": int(calibration["day_in_study"].nunique()),
            "uses_only_prior_observations": True,
        },
    }
    if len(calibration) < calibration_days or future.empty:
        return {
            **base,
            "status": "needs_more_history",
            "message": "This research view needs at least seven earlier wearable days and one later day.",
        }

    prediction = model.predict(d)
    residuals = d[model.outcomes].subtract(prediction)
    offset = residuals.loc[calibration.index].mean()
    adjusted = prediction.add(offset, axis="columns")
    latest_idx = future.index[-1]
    latest = d.loc[latest_idx]
    trend = {}
    for outcome in model.outcomes:
        observed = float(latest[outcome])
        expected = float(adjusted.loc[latest_idx, outcome])
        trend[outcome] = {
            "label": DISPLAY_NAMES[outcome],
            "observed": observed,
            "personal_baseline_model_estimate": expected,
            "difference_from_estimate": observed - expected,
            "interpretation": "Descriptive wearable difference only; no clinical interpretation.",
        }

    return {
        **base,
        "status": "research_demo_ready",
        "latest_observation": {
            "date": str(pd.Timestamp(latest["date"]).date()),
            "city": str(latest["city"]),
            "phase_display": str(latest["phase"]),
            "heat_context": heat_context(float(latest["heat_z"])),
            "daily_max_temperature_c": float(latest["T_max_C"]),
            "heatwave_flag": bool(latest["heatwave_flag_absolute"]),
        },
        "wearable_trends": trend,
    }


def write_report_files(report: dict, html_path: str | Path, json_path: str | Path) -> None:
    """Write a static, accessible research-demo page and its JSON payload."""
    html_path, json_path = Path(html_path), Path(json_path)
    html_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2) + "\n")

    warning = escape(report["data_status"] + ". " + report["clinical_status"])
    body = [
        "<h1>HeatCycle wearable research view</h1>",
        f'<p class="warning">{warning}</p>',
        f'<p><strong>Participant demo ID:</strong> {escape(report["participant_id"])}</p>',
    ]
    if report["status"] != "research_demo_ready":
        body.append(f'<p>{escape(report["message"])}</p>')
    else:
        observation = report["latest_observation"]
        body.extend([
            "<h2>Latest observed study day</h2>",
            "<ul>",
            f'<li>Date: {escape(observation["date"])}</li>',
            f'<li>Heat context: {escape(observation["heat_context"])}</li>',
            f'<li>Cycle phase shown: {escape(observation["phase_display"])} (display only)</li>',
            "</ul>",
            "<h2>Wearable trends vs. personal model estimate</h2>",
            "<table><thead><tr><th>Measure</th><th>Observed</th><th>Model estimate</th><th>Difference</th></tr></thead><tbody>",
        ])
        for item in report["wearable_trends"].values():
            body.append(
                "<tr><td>{}</td><td>{:.2f}</td><td>{:.2f}</td><td>{:+.2f}</td></tr>".format(
                    escape(item["label"]), item["observed"], item["personal_baseline_model_estimate"],
                    item["difference_from_estimate"],
                )
            )
        body.append("</tbody></table>")
    body.extend(["<h2>Safeguards</h2><ul>"] + [f"<li>{escape(item)}</li>" for item in report["safeguards"]] + ["</ul>"])
    html_path.write_text("""<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>HeatCycle research view</title>
<style>body{font-family:system-ui,sans-serif;max-width:850px;margin:40px auto;padding:0 20px;line-height:1.5}.warning{background:#fff3cd;border-left:5px solid #d39e00;padding:14px}table{border-collapse:collapse;width:100%}th,td{border:1px solid #ddd;padding:8px;text-align:left}th{background:#f5f5f5}</style>
</head><body>""" + "\n".join(body) + "</body></html>\n")
