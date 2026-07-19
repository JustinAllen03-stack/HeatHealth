"""Heatwave flagging — Section 4.

Consumes the daily weather table produced by ``weather.py`` (one row per
(city, date), warm season only) and adds heat-exposure features:

- ``heatwave_flag_absolute``   : fixed NWS-style threshold on heat index.
- ``heatwave_flag_percentile`` : local (per-city) climatological threshold on
                                 daily max temperature.
- ``heatwave_day_number``      : position (1, 2, 3, ...) within a *sustained*
                                 event, else 0 — the "dose" signal.
- ``lag1_T_max_C`` / ``lag2`` / ``lag3`` : prior 1–3 days' max temperature,
                                 because heat effects accumulate.

Design notes
------------
- The two flags are deliberately independent. Absolute captures "objectively
  dangerous" heat (Phoenix at 110 F); percentile captures "unusual *for here*"
  heat (Seattle at 100 F is a once-a-decade event, Phoenix at 100 F is a normal
  Tuesday). A cycle-vs-heat analysis wants both — physiological strain tracks
  absolute load, but behavioural / infrastructural unpreparedness tracks the
  local anomaly.
- Everything is computed *within* (city, year) blocks. The warm-season pull is
  May 1 – Sep 30, so consecutive rows inside one summer are calendar-consecutive,
  but Sep 30 -> next-May 1 is a 7-month gap. Runs and lags must not cross it.
- A single hot day is not a heatwave. ``heatwave_day_number`` only fires for runs
  of at least ``min_duration`` consecutive percentile-flagged days.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# NWS Heat Advisory begins around a heat index of 100 F; Excessive Heat Warning
# around 105 F. 100 F is the more inclusive, health-relevant default.
DEFAULT_ABSOLUTE_THRESHOLD_F = 100.0
DEFAULT_PERCENTILE = 97.5
DEFAULT_MIN_DURATION = 3  # consecutive days to count as a "sustained" event


# ---------------------------------------------------------------------------
# Absolute flag
# ---------------------------------------------------------------------------
def add_absolute_flag(
    df: pd.DataFrame,
    metric: str = "heat_index_max_F",
    threshold: float = DEFAULT_ABSOLUTE_THRESHOLD_F,
    out_col: str = "heatwave_flag_absolute",
) -> pd.DataFrame:
    """Flag days whose ``metric`` meets or exceeds a fixed threshold."""
    if metric not in df.columns:
        raise ValueError(f"metric column {metric!r} not in dataframe")
    df = df.copy()
    df[out_col] = (df[metric] >= threshold).astype(int)
    return df


# ---------------------------------------------------------------------------
# Percentile (local climatological) flag
# ---------------------------------------------------------------------------
def city_percentile_thresholds(
    df: pd.DataFrame,
    metric: str = "T_max_F",
    percentile: float = DEFAULT_PERCENTILE,
    by: str = "city",
) -> pd.Series:
    """Return the per-city threshold value at the given percentile of ``metric``.

    Computed over every warm-season day in the input. A day-of-year-windowed
    baseline would be a refinement; a single warm-season percentile per city is
    the defensible, transparent default.
    """
    if metric not in df.columns:
        raise ValueError(f"metric column {metric!r} not in dataframe")
    return df.groupby(by)[metric].quantile(percentile / 100.0)


def add_percentile_flag(
    df: pd.DataFrame,
    metric: str = "T_max_F",
    percentile: float = DEFAULT_PERCENTILE,
    by: str = "city",
    out_col: str = "heatwave_flag_percentile",
) -> pd.DataFrame:
    """Flag days whose ``metric`` exceeds the local (per-city) percentile.

    The threshold is the city's own ``percentile`` of ``metric``, so the same
    absolute temperature is a heatwave in a cool city and unremarkable in a hot
    one.
    """
    df = df.copy()
    thresholds = city_percentile_thresholds(df, metric=metric, percentile=percentile, by=by)
    df[out_col] = (df[metric] > df[by].map(thresholds)).astype(int)
    return df


# ---------------------------------------------------------------------------
# Sustained-event day numbering
# ---------------------------------------------------------------------------
def _day_number_within_blocks(
    flag: pd.Series,
    min_duration: int,
) -> np.ndarray:
    """Number consecutive runs of truthy ``flag`` as 1, 2, 3, ...

    Runs shorter than ``min_duration`` are zeroed out (not a sustained event).
    ``flag`` must already be ordered by date within a single contiguous block.
    """
    f = flag.to_numpy().astype(bool)
    n = len(f)
    day_num = np.zeros(n, dtype=int)
    i = 0
    while i < n:
        if not f[i]:
            i += 1
            continue
        j = i
        while j < n and f[j]:
            j += 1
        run_len = j - i
        if run_len >= min_duration:
            day_num[i:j] = np.arange(1, run_len + 1)
        i = j
    return day_num


def add_heatwave_day_number(
    df: pd.DataFrame,
    flag_col: str = "heatwave_flag_percentile",
    by: tuple[str, ...] = ("city", "year"),
    min_duration: int = DEFAULT_MIN_DURATION,
    date_col: str = "date",
    out_col: str = "heatwave_day_number",
) -> pd.DataFrame:
    """Add 1-based day index within sustained runs of ``flag_col``; 0 otherwise.

    Runs are found independently within each ``by`` block (default: per city,
    per year) so they never span the Sep->May off-season gap. A run must be at
    least ``min_duration`` days to count.
    """
    df = df.sort_values(list(by) + [date_col]).copy()
    df[out_col] = (
        df.groupby(list(by))[flag_col]
        .transform(lambda s: _day_number_within_blocks(s, min_duration))
    )
    return df


# ---------------------------------------------------------------------------
# Lagged exposure
# ---------------------------------------------------------------------------
def add_lags(
    df: pd.DataFrame,
    col: str = "T_max_C",
    lags: tuple[int, ...] = (1, 2, 3),
    by: tuple[str, ...] = ("city", "year"),
    date_col: str = "date",
) -> pd.DataFrame:
    """Add ``lag{k}_{col}`` columns for each k in ``lags``.

    Shifting happens within ``by`` blocks so a lag never reaches across the
    off-season gap into the previous summer. The first ``k`` days of each block
    get NaN for lag ``k`` (no prior day exists).
    """
    if col not in df.columns:
        raise ValueError(f"column {col!r} not in dataframe")
    df = df.sort_values(list(by) + [date_col]).copy()
    g = df.groupby(list(by))[col]
    for k in lags:
        df[f"lag{k}_{col}"] = g.shift(k)
    return df


# ---------------------------------------------------------------------------
# One-shot pipeline
# ---------------------------------------------------------------------------
def flag_heatwaves(
    df: pd.DataFrame,
    absolute_metric: str = "heat_index_max_F",
    absolute_threshold: float = DEFAULT_ABSOLUTE_THRESHOLD_F,
    percentile_metric: str = "T_max_F",
    percentile: float = DEFAULT_PERCENTILE,
    min_duration: int = DEFAULT_MIN_DURATION,
    lag_col: str = "T_max_C",
    lags: tuple[int, ...] = (1, 2, 3),
) -> pd.DataFrame:
    """Apply all Section 4 features and return the enriched dataframe.

    Column order is left stable except for the appended feature columns.
    """
    required = {"city", "date", "year", absolute_metric, percentile_metric, lag_col}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"input missing required columns: {missing}")

    out = add_absolute_flag(df, metric=absolute_metric, threshold=absolute_threshold)
    out = add_percentile_flag(out, metric=percentile_metric, percentile=percentile)
    out = add_heatwave_day_number(
        out,
        flag_col="heatwave_flag_percentile",
        min_duration=min_duration,
    )
    out = add_lags(out, col=lag_col, lags=lags)
    # Convenient boolean: is this day part of any sustained (percentile) event.
    out["in_sustained_event"] = (out["heatwave_day_number"] > 0).astype(int)
    return out.reset_index(drop=True)
