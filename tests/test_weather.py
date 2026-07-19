"""Sanity checks for weather.py. Runs offline; no network required."""

import numpy as np
import pandas as pd
import pytest

from heatcycle.weather import daily_from_hourly, heat_index_F


class TestHeatIndex:
    def test_mild_conditions_uses_simple_formula(self):
        """At 75 F / 40% RH the heat index should be near the air temperature."""
        hi = heat_index_F(np.array([75.0]), np.array([40.0]))
        assert 74 < hi[0] < 78, f"expected near 75, got {hi[0]}"

    def test_nws_reference_point_90F_70RH(self):
        """NWS chart gives ~106 F at 90 F / 70% RH. Allow +/- 2 F tolerance."""
        hi = heat_index_F(np.array([90.0]), np.array([70.0]))
        assert 104 <= hi[0] <= 108, f"expected ~106 F at 90/70, got {hi[0]:.1f}"

    def test_nws_reference_point_100F_50RH(self):
        """NWS chart gives ~119 F at 100 F / 50% RH."""
        hi = heat_index_F(np.array([100.0]), np.array([50.0]))
        assert 117 <= hi[0] <= 121, f"expected ~119 F at 100/50, got {hi[0]:.1f}"

    def test_low_humidity_correction_applies(self):
        """At 100 F / 10% RH, low-RH adjustment should pull heat index DOWN
        relative to the uncorrected Rothfusz value."""
        hi = heat_index_F(np.array([100.0]), np.array([10.0]))
        # With low-RH correction, HI should be LOWER than air temp (dry heat feels
        # less oppressive). NWS reference: ~94 F at 100 F / 10% RH.
        assert 92 <= hi[0] <= 100, f"expected 92-100 F at 100/10, got {hi[0]:.1f}"

    def test_high_humidity_correction_applies(self):
        """At 85 F / 95% RH, high-RH adjustment should raise the heat index."""
        hi = heat_index_F(np.array([85.0]), np.array([95.0]))
        # NWS chart is ~103 F.
        assert 100 <= hi[0] <= 106, f"expected ~103 F at 85/95, got {hi[0]:.1f}"

    def test_vectorized(self):
        temps = np.array([75, 85, 95, 105])
        rhs = np.array([40, 60, 40, 30])
        hi = heat_index_F(temps, rhs)
        assert hi.shape == (4,)
        # Monotone-ish increasing under warming.
        assert hi[0] < hi[-1]

    def test_nan_propagation(self):
        hi = heat_index_F(np.array([np.nan, 90.0]), np.array([50.0, np.nan]))
        assert np.isnan(hi[0])
        assert np.isnan(hi[1])


class TestDailyFromHourly:
    def test_aggregation_shapes(self):
        # Two days of synthetic hourly data.
        rng = pd.date_range("2023-07-15 00:00", "2023-07-16 23:00", freq="H")
        hourly = pd.DataFrame(
            {
                "datetime": rng,
                "T_F": 80 + 20 * np.sin(np.arange(len(rng)) * np.pi / 12),
                "RH_pct": 40 + 20 * np.cos(np.arange(len(rng)) * np.pi / 12),
                "apparent_T_F": 85 + 20 * np.sin(np.arange(len(rng)) * np.pi / 12),
                "date": rng.date,
            }
        )
        hourly["date"] = pd.to_datetime(hourly["date"])
        daily = daily_from_hourly(hourly)
        assert len(daily) == 2
        assert set(daily.columns) >= {
            "date", "T_max_F", "T_min_F", "T_mean_F",
            "RH_mean_pct", "heat_index_max_F",
        }
        # Sanity: max >= mean >= min for temp.
        for _, row in daily.iterrows():
            assert row["T_max_F"] >= row["T_mean_F"] >= row["T_min_F"]
