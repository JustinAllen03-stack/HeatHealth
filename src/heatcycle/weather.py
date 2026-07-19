"""Open-Meteo historical weather client.

Pulls hourly and daily reanalysis data (ERA5 / ERA5-Land) from the free
Open-Meteo archive API. No auth. Cached to disk keyed by (lat, lon, date range,
variables) so re-runs are free.

Usage
-----
    from heatcycle.weather import fetch_daily, fetch_cities

    df = fetch_daily(33.4484, -112.0740, "2023-06-01", "2023-08-31")
    all_cities = fetch_cities(cities_df, "2020-05-01", "2025-09-30", freq="daily")

Design notes
------------
- Fahrenheit + Celsius both returned; downstream code chooses.
- Heat index is computed here, not by Open-Meteo, so the formula is auditable.
- Cache lives at ``data/raw/_openmeteo_cache/`` and is git-ignored.
- Rate limiting: 0.6 s sleep between fresh (uncached) requests. Open-Meteo's
  published limit is 10k requests/day per IP; we stay well under.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
import requests
from tqdm import tqdm

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

# Cache lives inside the project's data/raw tree. Callers can override.
_DEFAULT_CACHE = (
    Path(__file__).resolve().parents[2].parent / "data" / "raw" / "_openmeteo_cache"
)


# ---------------------------------------------------------------------------
# Cache helpers
# ---------------------------------------------------------------------------
def _cache_key(lat: float, lon: float, start: str, end: str, variables: str) -> str:
    """Stable, filesystem-safe hash of the request parameters."""
    payload = f"{lat:.4f}_{lon:.4f}_{start}_{end}_{variables}"
    digest = hashlib.md5(payload.encode()).hexdigest()[:12]
    return f"{lat:.4f}_{lon:.4f}_{start}_{digest}.json"


def _cache_dir(override: Path | None = None) -> Path:
    d = override if override is not None else _DEFAULT_CACHE
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---------------------------------------------------------------------------
# Low-level fetch
# ---------------------------------------------------------------------------
def _fetch(
    lat: float,
    lon: float,
    start: str,
    end: str,
    variables: str,
    freq: str,
    cache_dir: Path | None = None,
    timeout: int = 60,
    retries: int = 3,
) -> dict:
    """Return the raw JSON payload for one Open-Meteo archive request.

    Parameters
    ----------
    freq : {"daily", "hourly"}
        Determines which query field the variables live in.
    variables : str
        Comma-separated variable names (Open-Meteo naming).
    """
    if freq not in {"daily", "hourly"}:
        raise ValueError("freq must be 'daily' or 'hourly'")

    cache = _cache_dir(cache_dir)
    key = _cache_key(lat, lon, start, end, f"{freq}:{variables}")
    path = cache / key
    if path.exists():
        return json.loads(path.read_text())

    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start,
        "end_date": end,
        freq: variables,
        "temperature_unit": "fahrenheit",
        "windspeed_unit": "mph",
        "timezone": "auto",
    }

    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            r = requests.get(ARCHIVE_URL, params=params, timeout=timeout)
            r.raise_for_status()
            data = r.json()
            path.write_text(json.dumps(data))
            time.sleep(0.6)  # polite
            return data
        except requests.HTTPError as e:
            last_err = e
            # 4xx errors won't succeed on retry; break early.
            if 400 <= r.status_code < 500 and r.status_code != 429:
                break
            time.sleep(2 * (attempt + 1))
        except requests.RequestException as e:
            last_err = e
            time.sleep(2 * (attempt + 1))

    raise RuntimeError(f"Open-Meteo fetch failed for ({lat}, {lon}) {start}..{end}: {last_err}")


# ---------------------------------------------------------------------------
# Public API — daily
# ---------------------------------------------------------------------------
def fetch_daily(
    lat: float,
    lon: float,
    start: str,
    end: str,
    cache_dir: Path | None = None,
) -> pd.DataFrame:
    """Fetch daily temperature and humidity for one location.

    Returns
    -------
    DataFrame with columns:
        date, T_max_F, T_min_F, T_mean_F,
        T_max_C, T_min_C, T_mean_C,
        apparent_T_max_F, precipitation_sum_mm,
        year, month, day_of_year
    """
    variables = (
        "temperature_2m_max,temperature_2m_min,temperature_2m_mean,"
        "apparent_temperature_max,precipitation_sum"
    )
    data = _fetch(lat, lon, start, end, variables, freq="daily", cache_dir=cache_dir)
    df = pd.DataFrame(data["daily"])
    df = df.rename(
        columns={
            "time": "date",
            "temperature_2m_max": "T_max_F",
            "temperature_2m_min": "T_min_F",
            "temperature_2m_mean": "T_mean_F",
            "apparent_temperature_max": "apparent_T_max_F",
            "precipitation_sum": "precipitation_sum_mm",
        }
    )
    df["date"] = pd.to_datetime(df["date"])
    # Celsius companion columns.
    for f_col, c_col in [("T_max_F", "T_max_C"), ("T_min_F", "T_min_C"), ("T_mean_F", "T_mean_C")]:
        df[c_col] = (df[f_col] - 32.0) * 5.0 / 9.0
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["day_of_year"] = df["date"].dt.dayofyear
    return df


# ---------------------------------------------------------------------------
# Public API — hourly (for heat-index calculation)
# ---------------------------------------------------------------------------
def fetch_hourly(
    lat: float,
    lon: float,
    start: str,
    end: str,
    cache_dir: Path | None = None,
) -> pd.DataFrame:
    """Fetch hourly temperature and humidity.

    Needed for heat-index calculation (which requires paired T + RH),
    and for computing heat-index maxima per day rather than daily means.
    """
    variables = "temperature_2m,relativehumidity_2m,apparent_temperature,dewpoint_2m,windspeed_10m"
    data = _fetch(lat, lon, start, end, variables, freq="hourly", cache_dir=cache_dir)
    df = pd.DataFrame(data["hourly"])
    df = df.rename(
        columns={
            "time": "datetime",
            "temperature_2m": "T_F",
            "relativehumidity_2m": "RH_pct",
            "apparent_temperature": "apparent_T_F",
            "dewpoint_2m": "dewpoint_F",
            "windspeed_10m": "wind_mph",
        }
    )
    df["datetime"] = pd.to_datetime(df["datetime"])
    df["T_C"] = (df["T_F"] - 32.0) * 5.0 / 9.0
    df["date"] = df["datetime"].dt.date
    df["date"] = pd.to_datetime(df["date"])
    df["hour"] = df["datetime"].dt.hour
    return df


# ---------------------------------------------------------------------------
# Heat index — NWS Rothfusz regression
# ---------------------------------------------------------------------------
def heat_index_F(T_F: pd.Series | np.ndarray, RH_pct: pd.Series | np.ndarray) -> np.ndarray:
    """Compute NWS heat index in Fahrenheit.

    Implements the Rothfusz regression with the standard low-RH and low-T
    corrections used by NWS. Below 80 F, returns the simple average of the
    Steadman formula (which is what NWS does in practice).

    Notes
    -----
    - Inputs must be aligned length-wise.
    - Returns NaN where either input is NaN.
    - Reference: https://www.wpc.ncep.noaa.gov/html/heatindex_equation.shtml
    """
    T = np.asarray(T_F, dtype=float)
    RH = np.asarray(RH_pct, dtype=float)

    # Simple Steadman formula, always computed.
    hi_simple = 0.5 * (T + 61.0 + ((T - 68.0) * 1.2) + (RH * 0.094))

    # Full Rothfusz regression.
    hi_full = (
        -42.379
        + 2.04901523 * T
        + 10.14333127 * RH
        - 0.22475541 * T * RH
        - 0.00683783 * T * T
        - 0.05481717 * RH * RH
        + 0.00122874 * T * T * RH
        + 0.00085282 * T * RH * RH
        - 0.00000199 * T * T * RH * RH
    )

    # Low-humidity adjustment: RH < 13 and 80 <= T <= 112
    low_rh = (RH < 13) & (T >= 80) & (T <= 112)
    # Clip inside sqrt to avoid warnings/NaN outside the adjustment's valid range.
    sqrt_arg = np.clip((17 - np.abs(T - 95.0)) / 17.0, 0.0, None)
    adj_low_rh = ((13 - RH) / 4.0) * np.sqrt(sqrt_arg)
    hi_full = np.where(low_rh, hi_full - adj_low_rh, hi_full)

    # High-humidity adjustment: RH > 85 and 80 <= T <= 87
    high_rh = (RH > 85) & (T >= 80) & (T <= 87)
    adj_high_rh = ((RH - 85) / 10.0) * ((87 - T) / 5.0)
    hi_full = np.where(high_rh, hi_full + adj_high_rh, hi_full)

    # Use full formula only when the simple formula already suggests >= 80 F;
    # otherwise fall back to the simple formula (NWS convention).
    hi = np.where(hi_simple >= 80.0, hi_full, hi_simple)

    # Propagate NaNs.
    hi = np.where(np.isnan(T) | np.isnan(RH), np.nan, hi)
    return hi


def daily_from_hourly(hourly_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate hourly data into daily metrics including heat-index max.

    Returns
    -------
    DataFrame with columns:
        date, T_max_F, T_min_F, T_mean_F, RH_mean_pct, RH_min_pct,
        heat_index_max_F, heat_index_mean_F, apparent_T_max_F
    """
    hourly_df = hourly_df.copy()
    hourly_df["heat_index_F"] = heat_index_F(hourly_df["T_F"], hourly_df["RH_pct"])

    agg = (
        hourly_df.groupby("date")
        .agg(
            T_max_F=("T_F", "max"),
            T_min_F=("T_F", "min"),
            T_mean_F=("T_F", "mean"),
            RH_mean_pct=("RH_pct", "mean"),
            RH_min_pct=("RH_pct", "min"),
            heat_index_max_F=("heat_index_F", "max"),
            heat_index_mean_F=("heat_index_F", "mean"),
            apparent_T_max_F=("apparent_T_F", "max"),
        )
        .reset_index()
    )
    return agg


# ---------------------------------------------------------------------------
# Batch API — fetch for all cities
# ---------------------------------------------------------------------------
def fetch_cities(
    cities_df: pd.DataFrame,
    start: str,
    end: str,
    freq: str = "daily",
    with_heat_index: bool = True,
    cache_dir: Path | None = None,
) -> pd.DataFrame:
    """Pull weather for every city in a cities DataFrame and stack.

    Parameters
    ----------
    cities_df : DataFrame with at least 'city', 'lat', 'lon' columns.
    start, end : ISO date strings.
    freq : "daily" or "hourly-with-daily-agg".
        "daily" pulls Open-Meteo's daily variables directly (fast, no heat index).
        "hourly-with-daily-agg" pulls hourly and computes daily heat-index max
        locally (slower, richer output, needed for heatwave flagging).
    with_heat_index : if True and freq=="daily", also pulls hourly RH to compute
        heat_index_max_F. If False, heat_index columns are omitted.
    """
    required = {"city", "lat", "lon"}
    missing = required - set(cities_df.columns)
    if missing:
        raise ValueError(f"cities_df missing required columns: {missing}")

    frames: list[pd.DataFrame] = []
    for _, row in tqdm(cities_df.iterrows(), total=len(cities_df), desc="cities"):
        city, lat, lon = row["city"], float(row["lat"]), float(row["lon"])

        if freq == "hourly-with-daily-agg" or (freq == "daily" and with_heat_index):
            hourly = fetch_hourly(lat, lon, start, end, cache_dir=cache_dir)
            daily = daily_from_hourly(hourly)
            # Celsius companions for parity with fetch_daily()'s output.
            for f_col, c_col in [
                ("T_max_F", "T_max_C"),
                ("T_min_F", "T_min_C"),
                ("T_mean_F", "T_mean_C"),
            ]:
                daily[c_col] = (daily[f_col] - 32.0) * 5.0 / 9.0
            daily["date"] = pd.to_datetime(daily["date"])
            daily["year"] = daily["date"].dt.year
            daily["month"] = daily["date"].dt.month
            daily["day_of_year"] = daily["date"].dt.dayofyear
        else:
            daily = fetch_daily(lat, lon, start, end, cache_dir=cache_dir)

        daily.insert(0, "city", city)
        daily.insert(1, "lat", lat)
        daily.insert(2, "lon", lon)
        frames.append(daily)

    return pd.concat(frames, ignore_index=True)


# ---------------------------------------------------------------------------
# Summer-season convenience
# ---------------------------------------------------------------------------
def fetch_summer_only(
    cities_df: pd.DataFrame,
    years: Iterable[int],
    with_heat_index: bool = True,
    cache_dir: Path | None = None,
) -> pd.DataFrame:
    """Fetch May 1 – Sept 30 for each year, stacked, filtered to those months.

    Convenience wrapper for the project use case: we only care about warm-season
    days but the archive API doesn't natively support 'summer only'.
    """
    frames = []
    for year in years:
        start = f"{year}-05-01"
        end = f"{year}-09-30"
        frames.append(
            fetch_cities(
                cities_df,
                start=start,
                end=end,
                freq="daily",
                with_heat_index=with_heat_index,
                cache_dir=cache_dir,
            )
        )
    out = pd.concat(frames, ignore_index=True)
    # Belt-and-suspenders: enforce month filter.
    out = out[out["month"].between(5, 9)].reset_index(drop=True)
    return out
