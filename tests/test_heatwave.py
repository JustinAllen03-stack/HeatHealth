"""Tests for heatwave.py — Section 4 flagging. Offline; no network required."""

import numpy as np
import pandas as pd
import pytest

from heatcycle.heatwave import (
    add_absolute_flag,
    add_heatwave_day_number,
    add_lags,
    add_percentile_flag,
    city_percentile_thresholds,
    flag_heatwaves,
    _day_number_within_blocks,
)


def _toy(city="Phoenix", year=2023, tmax=None, hi=None):
    """One contiguous summer block of daily rows for a single city."""
    n = len(tmax)
    dates = pd.date_range(f"{year}-07-01", periods=n, freq="D")
    return pd.DataFrame(
        {
            "city": city,
            "date": dates,
            "year": year,
            "T_max_F": tmax,
            "T_max_C": [(t - 32) * 5 / 9 for t in tmax],
            "heat_index_max_F": hi if hi is not None else tmax,
        }
    )


class TestAbsoluteFlag:
    def test_threshold_inclusive(self):
        df = _toy(tmax=[99, 100, 101], hi=[99, 100, 101])
        out = add_absolute_flag(df, threshold=100.0)
        assert out["heatwave_flag_absolute"].tolist() == [0, 1, 1]

    def test_uses_heat_index_by_default(self):
        df = _toy(tmax=[120, 120], hi=[95, 105])
        out = add_absolute_flag(df, threshold=100.0)
        # Flag follows heat_index_max_F, not T_max_F.
        assert out["heatwave_flag_absolute"].tolist() == [0, 1]

    def test_missing_metric_raises(self):
        df = _toy(tmax=[100], hi=[100])
        with pytest.raises(ValueError):
            add_absolute_flag(df, metric="nope")


class TestPercentileFlag:
    def test_per_city_threshold(self):
        # Phoenix runs hot, Seattle cool. Same 95 F day is a heatwave for Seattle
        # but not for Phoenix.
        phx = _toy("Phoenix", 2023, tmax=[105, 106, 107, 108, 95])
        sea = _toy("Seattle", 2023, tmax=[70, 72, 74, 76, 95])
        df = pd.concat([phx, sea], ignore_index=True)
        out = add_percentile_flag(df, metric="T_max_F", percentile=90.0)
        phx_95 = out[(out.city == "Phoenix") & (out.T_max_F == 95)]["heatwave_flag_percentile"].iloc[0]
        sea_95 = out[(out.city == "Seattle") & (out.T_max_F == 95)]["heatwave_flag_percentile"].iloc[0]
        assert phx_95 == 0, "95F should be below Phoenix's 90th pct"
        assert sea_95 == 1, "95F should be above Seattle's 90th pct"

    def test_thresholds_helper(self):
        df = _toy(tmax=list(range(90, 110)))  # 90..109
        th = city_percentile_thresholds(df, metric="T_max_F", percentile=50.0)
        assert abs(th["Phoenix"] - 99.5) < 1.0  # median of 90..109


class TestDayNumbering:
    def test_run_numbering_and_min_duration(self):
        # flags:      0 1 1 1 0 1 1 0
        # run of 3 (>=3) -> 1,2,3 ; run of 2 (<3) -> 0,0
        flag = pd.Series([0, 1, 1, 1, 0, 1, 1, 0])
        out = _day_number_within_blocks(flag, min_duration=3)
        assert out.tolist() == [0, 1, 2, 3, 0, 0, 0, 0]

    def test_min_duration_one_counts_all(self):
        flag = pd.Series([1, 0, 1, 1])
        out = _day_number_within_blocks(flag, min_duration=1)
        assert out.tolist() == [1, 0, 1, 2]

    def test_runs_do_not_cross_year_blocks(self):
        # Two summers, each a 3-day run at the end. Numbering must restart.
        y1 = _toy("Phoenix", 2022, tmax=[80, 110, 111, 112], hi=[80, 110, 111, 112])
        y2 = _toy("Phoenix", 2023, tmax=[80, 110, 111, 112], hi=[80, 110, 111, 112])
        df = pd.concat([y1, y2], ignore_index=True)
        df = add_percentile_flag(df, metric="T_max_F", percentile=25.0)
        out = add_heatwave_day_number(df, min_duration=3)
        out = out.sort_values(["year", "date"])
        nums = out.groupby("year")["heatwave_day_number"].apply(list).to_dict()
        assert nums[2022] == [0, 1, 2, 3]
        assert nums[2023] == [0, 1, 2, 3]


class TestLags:
    def test_basic_shift(self):
        df = _toy(tmax=[100, 101, 102, 103])
        out = add_lags(df, col="T_max_C", lags=(1, 2))
        # First rows are NaN; later rows equal the shifted value.
        assert np.isnan(out["lag1_T_max_C"].iloc[0])
        assert np.isnan(out["lag2_T_max_C"].iloc[1])
        assert abs(out["lag1_T_max_C"].iloc[1] - out["T_max_C"].iloc[0]) < 1e-9
        assert abs(out["lag2_T_max_C"].iloc[3] - out["T_max_C"].iloc[1]) < 1e-9

    def test_lags_do_not_cross_year(self):
        y1 = _toy("Phoenix", 2022, tmax=[100, 101])
        y2 = _toy("Phoenix", 2023, tmax=[200, 201])
        df = pd.concat([y1, y2], ignore_index=True)
        out = add_lags(df, col="T_max_F", lags=(1,)).sort_values(["year", "date"])
        first_2023 = out[out.year == 2023].iloc[0]
        # The first 2023 day must NOT borrow the last 2022 day.
        assert np.isnan(first_2023["lag1_T_max_F"])


class TestPipeline:
    def test_end_to_end_columns(self):
        df = _toy("Phoenix", 2023, tmax=[95, 111, 112, 113, 90], hi=[95, 108, 109, 110, 90])
        out = flag_heatwaves(df, percentile=25.0, min_duration=3)
        for c in [
            "heatwave_flag_absolute",
            "heatwave_flag_percentile",
            "heatwave_day_number",
            "lag1_T_max_C",
            "lag2_T_max_C",
            "lag3_T_max_C",
            "in_sustained_event",
        ]:
            assert c in out.columns
        # The 3-day 111/112/113 stretch is the sustained event.
        assert out["heatwave_day_number"].max() == 3
        assert out["in_sustained_event"].sum() == 3

    def test_missing_input_raises(self):
        df = pd.DataFrame({"city": ["X"], "date": [pd.Timestamp("2023-07-01")]})
        with pytest.raises(ValueError):
            flag_heatwaves(df)
