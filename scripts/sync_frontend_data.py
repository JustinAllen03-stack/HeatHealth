#!/usr/bin/env python
"""Regenerate frontend showcase data from the HeatCycle backend datasets.

Reads (never modifies):
  data/raw/cities.csv
  data/raw/weather_daily_flagged.csv
  data/processed/cohort_positive.csv
  eval_report.md  (validity point estimates + pass/fail)

Writes:
  frontend/src/data/generatedFromBackend.ts

The predictive classifier is intentionally left out — ModelSection already
shows a "coming soon" slot for that. Validity mixed-effects point estimates
are synced from eval_report.md; CIs stay in the hand-maintained
benchmarkData.ts modelCoefficients block until the teammate model lands.

Usage:
    python scripts/sync_frontend_data.py
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "frontend" / "src" / "data" / "generatedFromBackend.ts"

TRUTH = {
    "resting_HR_bpm": 1.8,
    "RMSSD_ms": -2.5,
    "sleep_efficiency_pct": -1.2,
    "wrist_skin_temp_dev_C": 0.1,
}
UNITS = {
    "resting_HR_bpm": "bpm",
    "RMSSD_ms": "ms",
    "sleep_efficiency_pct": "%",
    "wrist_skin_temp_dev_C": "°C",
}
CANONICAL = "resting_HR_bpm"
NULL_CAVEAT = (
    "Flags a documented sub-1% finite-sample artifact at n=25,200 "
    "(heat_z and luteal are uncorrelated, r=-0.007). Under a cluster-robust "
    "fixed-effects estimator the null CI is [-0.0002, +0.017] and includes zero."
)

CLIMATE_LABELS = {
    "arid": "arid",
    "semi_arid": "semi-arid",
    "humid_subtropical": "humid subtropical",
    "humid_continental": "humid continental",
    "marine_west_coast": "marine west coast",
}


def pretty_city(slug: str) -> str:
    return slug.replace("_", " ")


def parse_eval_report(path: Path) -> dict[str, dict]:
    """Parse eval_report.md table into per-outcome recovery/null/hc values."""
    text = path.read_text()
    # | `resting_HR_bpm` | +1.803 (+1.80) PASS | +0.027 PASS | -0.052 PASS |
    pat = re.compile(
        r"\|\s*`([^`]+)`\s*\|\s*([+-]?\d+\.\d+)\s*\([^)]+\)\s*(PASS|FAIL)\s*"
        r"\|\s*([+-]?\d+\.\d+)\s*(PASS|FAIL)\s*"
        r"\|\s*([+-]?\d+\.\d+)\s*(PASS|FAIL)\s*\|"
    )
    out: dict[str, dict] = {}
    for m in pat.finditer(text):
        outcome, rec, rec_ok, nul, nul_ok, hc, hc_ok = m.groups()
        out[outcome] = {
            "recoveredValue": float(rec),
            "recoveryPass": rec_ok == "PASS",
            "nullValue": float(nul),
            "nullPass": nul_ok == "PASS",
            "hcSubgroupValue": float(hc),
            "hcSubgroupPass": hc_ok == "PASS",
        }
    if set(out) != set(TRUTH):
        missing = set(TRUTH) - set(out)
        raise SystemExit(f"eval_report.md missing outcomes: {sorted(missing)}")
    return out


def daterange(start: date, end: date):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def ts_literal(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cities", default="data/raw/cities.csv")
    ap.add_argument("--weather", default="data/raw/weather_daily_flagged.csv")
    ap.add_argument("--cohort", default="data/processed/cohort_positive.csv")
    ap.add_argument("--eval", default="eval_report.md")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()

    cities = pd.read_csv(ROOT / args.cities)
    weather = pd.read_csv(ROOT / args.weather, parse_dates=["date"])
    cohort = pd.read_csv(ROOT / args.cohort, parse_dates=["date"])
    eval_rows = parse_eval_report(ROOT / args.eval)

    # --- site stats ---
    years = sorted(int(y) for y in weather["year"].unique())
    participants = int(cohort["participant_id"].nunique())
    participant_days = int(len(cohort))
    window_days = int(cohort.groupby("participant_id").size().iloc[0])
    parts = cohort.drop_duplicates("participant_id")
    hc_frac = float(parts["hormonal_contraceptive_user"].mean())
    age_min = int(cohort["age_years"].min())
    age_max = int(cohort["age_years"].max())
    phase_order = ["menstrual", "follicular", "ovulatory", "luteal"]
    present = set(cohort["phase"].dropna().unique().tolist())
    phases = [p for p in phase_order if p in present] + sorted(present - set(phase_order))
    # Canonical outcome must pass all three (definition of the shipped benchmark).
    can = eval_rows[CANONICAL]
    canonical_pass_count = sum(
        [can["recoveryPass"], can["nullPass"], can["hcSubgroupPass"]]
    )

    site_stats = {
        "cityCount": int(len(cities)),
        "weatherYearRange": f"{years[0]}–{years[-1]}",
        "participantDays": participant_days,
        "validityTestsPassed": f"{canonical_pass_count} of 3",
    }

    # --- validity + null % ---
    validity_results = []
    null_results = []
    for outcome, truth in TRUTH.items():
        e = eval_rows[outcome]
        row = {
            "outcome": outcome,
            "isCanonical": outcome == CANONICAL,
            "recoveredValue": e["recoveredValue"],
            "truthValue": truth,
            "unitLabel": UNITS[outcome],
            "recoveryPass": e["recoveryPass"],
            "nullValue": e["nullValue"],
            "nullPass": e["nullPass"],
            "hcSubgroupValue": e["hcSubgroupValue"],
            "hcSubgroupPass": e["hcSubgroupPass"],
        }
        if outcome == "wrist_skin_temp_dev_C" and not e["nullPass"]:
            row["nullCaveat"] = NULL_CAVEAT
        validity_results.append(row)
        null_results.append(
            {
                "outcome": outcome,
                "recoveredPctOfTruth": round(
                    abs(e["nullValue"]) / abs(truth) * 100, 1
                ),
                "unitLabel": UNITS[outcome],
            }
        )

    # --- cities + heatwave aggregates ---
    city_rows = []
    heatwave_rows = []
    for _, c in cities.iterrows():
        slug = str(c["city"])
        name = pretty_city(slug)
        climate = CLIMATE_LABELS.get(str(c["climate_type"]), str(c["climate_type"]).replace("_", " "))
        city_rows.append(
            {"name": name, "state": str(c["state"]), "climateType": climate}
        )
        g = weather[weather["city"] == slug]
        yearly = [
            int(g.loc[g["year"] == y, "heatwave_flag_absolute"].sum()) for y in years
        ]
        heatwave_rows.append(
            {
                "name": name,
                "lat": float(c["lat"]),
                "lon": float(c["lon"]),
                "absoluteHeatwaveDays": int(g["heatwave_flag_absolute"].sum()),
                "percentileHeatwaveDays": int(g["heatwave_flag_percentile"].sum()),
                "yearlyHeatwaveDays": yearly,
            }
        )
    heatwave_rows.sort(key=lambda r: (-r["absoluteHeatwaveDays"], r["name"]))

    cohort_summary = {
        "participantsPerCohort": participants,
        "windowDays": window_days,
        "cyclesRepresented": "~3 menstrual cycles",
        "hcUserFraction": round(hc_frac, 4),
        "phases": phases,
        "ageRange": f"{age_min}–{age_max}",
    }

    # Full-calendar absolute heatwave flags (pad off-season days as 0).
    # Weather coverage is warm-season only (May–Sep); padding keeps the
    # GitHub-style calendar date-aligned.
    cal_start = date(years[0], 1, 1)
    cal_end = date(years[-1], 12, 31)
    daily_series = []
    state_by_slug = {str(r["city"]): str(r["state"]) for _, r in cities.iterrows()}
    for slug in cities["city"]:
        slug = str(slug)
        g = weather[weather["city"] == slug].set_index("date").sort_index()
        # Normalize index to date for lookup
        flag_map = {
            (ts.date() if hasattr(ts, "date") else ts): int(v)
            for ts, v in g["heatwave_flag_absolute"].items()
        }
        flags = [flag_map.get(d, 0) for d in daterange(cal_start, cal_end)]
        daily_series.append(
            {
                "city": pretty_city(slug),
                "state": state_by_slug[slug],
                "startDate": cal_start.isoformat(),
                "flags": flags,
            }
        )

    # Validity model summary (non-HC recovery sample) — not the teammate classifier.
    non_hc = cohort[cohort["hormonal_contraceptive_user"] == 0]
    validity_model_summary = {
        "formula": "outcome ~ heat_z * luteal + (1 | participant_id)",
        "nObservations": int(len(non_hc)),
        "nParticipants": int(non_hc["participant_id"].nunique()),
    }

    weather_min = weather["date"].min().date().isoformat()
    weather_max = weather["date"].max().date().isoformat()
    pct_rate = float(cohort["heatwave_flag_percentile"].mean())

    meta = {
        "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sources": {
            "cities": args.cities,
            "weather": args.weather,
            "cohort": args.cohort,
            "eval": args.eval,
        },
        "weatherCoverage": {
            "minDate": weather_min,
            "maxDate": weather_max,
            "note": "Warm-season days only in raw weather (May–Sep); calendars padded to full years.",
        },
        "cohortPercentileFlagRate": round(pct_rate, 4),
    }

    out_path = Path(args.out)
    lines = [
        "// AUTO-GENERATED by scripts/sync_frontend_data.py — do not edit by hand.",
        "// Regenerate: python scripts/sync_frontend_data.py",
        f"// Generated at {meta['generatedAt']}",
        "",
        "export const generatedMeta = "
        + ts_literal(meta)
        + " as const;",
        "",
        "export const generatedSiteStats = " + ts_literal(site_stats) + " as const;",
        "",
        "export const generatedValidityResults = "
        + ts_literal(validity_results)
        + " as const;",
        "",
        "export const generatedNullResults = " + ts_literal(null_results) + " as const;",
        "",
        "export const generatedCities = " + ts_literal(city_rows) + " as const;",
        "",
        "export const generatedCityHeatwaveData = "
        + ts_literal(heatwave_rows)
        + " as const;",
        "",
        "export const generatedCohortSummary = "
        + ts_literal(cohort_summary)
        + " as const;",
        "",
        "export const generatedValidityModelSummary = "
        + ts_literal(validity_model_summary)
        + " as const;",
        "",
        "export const generatedHeatwaveDailySeries = "
        + ts_literal(daily_series)
        + " as const;",
        "",
    ]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines))
    print(f"wrote {out_path.relative_to(ROOT)}")
    print(f"  cities={len(city_rows)}  weather={weather_min}→{weather_max}")
    print(f"  cohort n={participants} days={participant_days} hc={hc_frac:.4f}")
    print(f"  calendar days/city={len(daily_series[0]['flags'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
