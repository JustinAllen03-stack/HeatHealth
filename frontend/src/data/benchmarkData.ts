/**
 * HeatCycle frontend data seam.
 *
 * Dataset-backed values (cities, weather heatwave stats, cohort summary,
 * validity results, calendar series) are generated from the Python backend by:
 *
 *   python scripts/sync_frontend_data.py
 *
 * → frontend/src/data/generatedFromBackend.ts
 *
 * Static copy (limitations, dataSources) and validity-model CIs live here.
 * The teammate predictive classifier is NOT wired yet — see ModelSection
 * "coming soon" slot.
 */

import {
  generatedCities,
  generatedCityHeatwaveData,
  generatedCohortSummary,
  generatedHeatwaveDailySeries,
  generatedNullResults,
  generatedSiteStats,
  generatedValidityModelSummary,
  generatedValidityResults,
} from "./generatedFromBackend";

export interface SiteStats {
  cityCount: number;
  weatherYearRange: string;
  participantDays: number;
  validityTestsPassed: string;
}

export const siteStats: SiteStats = { ...generatedSiteStats };

export interface ValidityResult {
  outcome: string;
  isCanonical: boolean;
  recoveredValue: number;
  truthValue: number;
  unitLabel: string;
  recoveryPass: boolean;
  nullValue: number;
  nullPass: boolean;
  nullCaveat?: string;
  hcSubgroupValue: number;
  hcSubgroupPass: boolean;
}

export const validityResults: ValidityResult[] = generatedValidityResults.map((r) => ({
  ...r,
}));

export interface NullResult {
  outcome: string;
  recoveredPctOfTruth: number;
  unitLabel: string;
}

/** Null cohort: recovered effect as % of the positive cohort's truth magnitude. */
export const nullResults: NullResult[] = generatedNullResults.map((r) => ({ ...r }));

export interface City {
  name: string;
  state: string;
  climateType: string;
}

export const cities: City[] = generatedCities.map((c) => ({ ...c }));

export interface CityHeatwave {
  name: string;
  lat: number;
  lon: number;
  absoluteHeatwaveDays: number; // warm-season ERA5 days, absolute threshold
  percentileHeatwaveDays: number; // per-city 97.5th percentile definition
  yearlyHeatwaveDays: number[]; // one entry per year in weatherYearRange order
}

export const cityHeatwaveData: CityHeatwave[] = generatedCityHeatwaveData.map((c) => ({
  ...c,
  yearlyHeatwaveDays: [...c.yearlyHeatwaveDays],
}));

export interface CohortSummary {
  participantsPerCohort: number;
  windowDays: number;
  cyclesRepresented: string;
  hcUserFraction: number;
  phases: string[];
  ageRange: string;
}

export const cohortSummary: CohortSummary = {
  ...generatedCohortSummary,
  phases: [...generatedCohortSummary.phases],
};

export interface Limitation {
  title: string;
  body: string;
}

export const limitations: Limitation[] = [
  {
    title: "Synthetic physiology",
    body: "All cycle-phase, hormone, and physiological outcome data is simulated. Not for clinical or individual use.",
  },
  {
    title: "Heatwave-flag days are rare by design",
    body: "The percentile-based heatwave flag fires on roughly 2–4% of participant-days, since it is each city's own 97.5th percentile. The underlying recovery tests are driven by continuous heat exposure (a per-city heat z-score), not the binary flag. Raw weather covers warm-season months (May–Sep).",
  },
  {
    title: "Demographic seeding uses single-dimension marginals",
    body: "CDC BRFSS provides female-only or age-only breakouts, never crossed cells. Combining them to seed cohort covariates assumes independence between sex and age composition within a state.",
  },
  {
    title: "Phase labels are currently noise-free",
    body: "Cycle phase labels have zero injected label noise by default so validity tests stay clean. Calibrated label noise is a supported, documented configuration option, off by default.",
  },
  {
    title: "Weather is grid-cell resolution",
    body: "Weather data comes from ERA5/ERA5-Land reanalysis (grid-cell), not individual weather stations.",
  },
];

export interface DataSource {
  name: string;
  role: string;
  license: string;
}

export const dataSources: DataSource[] = [
  {
    name: "Open-Meteo historical archive (ERA5 / ERA5-Land)",
    role: "Real daily weather and heatwave features for all 12 cities, warm season 2020–2025 (May–Sep)",
    license: "CC BY 4.0",
  },
  {
    name: "CDC BRFSS (dttw-5yxu)",
    role: "Real demographic marginals used to seed cohort age, BMI, and parity",
    license: "Public domain",
  },
];

export const GITHUB_URL = "https://github.com/JustinAllen03-stack/HeatHealth";

export interface DailyHeatwaveSeries {
  city: string;
  state: string;
  startDate: string; // ISO date of index 0
  flags: number[]; // one 0/1 per day (absolute heatwave flag; off-season padded with 0)
}

/** Real absolute heatwave flags from data/raw/weather_daily_flagged.csv (full-year padded). */
export const heatwaveDailySeries: DailyHeatwaveSeries[] =
  generatedHeatwaveDailySeries.map((s) => ({
    city: s.city,
    state: s.state,
    startDate: s.startDate,
    flags: [...s.flags],
  }));

// ---------------------------------------------------------------------------
// Validity mixed-effects coefficients (NOT the teammate predictive classifier).
// Point estimates are kept in sync with eval_report.md via the generated file;
// 95% CIs below match the shipped DATASHEET / prior validity runs.
// ---------------------------------------------------------------------------

export interface ModelCoefficient {
  outcome: string;
  test: "recovery" | "null" | "hc";
  coef: number;
  ciLow: number;
  ciHigh: number;
}

function coefFor(
  outcome: string,
  test: ModelCoefficient["test"],
  ciLow: number,
  ciHigh: number,
): ModelCoefficient {
  const row = validityResults.find((r) => r.outcome === outcome)!;
  const coef =
    test === "recovery"
      ? row.recoveredValue
      : test === "null"
        ? row.nullValue
        : row.hcSubgroupValue;
  return { outcome, test, coef, ciLow, ciHigh };
}

export const modelCoefficients: ModelCoefficient[] = [
  coefFor("resting_HR_bpm", "recovery", 1.717, 1.889),
  coefFor("resting_HR_bpm", "null", -0.046, 0.099),
  coefFor("resting_HR_bpm", "hc", -0.202, 0.097),
  coefFor("RMSSD_ms", "recovery", -2.686, -2.348),
  coefFor("RMSSD_ms", "null", -0.054, 0.235),
  coefFor("RMSSD_ms", "hc", -0.372, 0.217),
  coefFor("sleep_efficiency_pct", "recovery", -1.254, -1.117),
  coefFor("sleep_efficiency_pct", "null", -0.112, 0.004),
  coefFor("sleep_efficiency_pct", "hc", -0.126, 0.114),
  coefFor("wrist_skin_temp_dev_C", "recovery", 0.092, 0.105),
  coefFor("wrist_skin_temp_dev_C", "null", 0.002, 0.014),
  coefFor("wrist_skin_temp_dev_C", "hc", -0.01, 0.014),
];

/** Sample sizes for the validity mixed-effects recovery fit (non-HC positive cohort). */
export const modelSummary = {
  formula: generatedValidityModelSummary.formula,
  nObservations: generatedValidityModelSummary.nObservations,
  nParticipants: generatedValidityModelSummary.nParticipants,
};
