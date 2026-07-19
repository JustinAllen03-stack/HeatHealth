"""Dependency-light, interpretable ML baseline for the HeatCycle benchmark.

This is deliberately a *research baseline*, not a clinical model.  It learns a
regularised linear mapping from weather, cycle phase, and participant covariates
to a simulated wearable outcome.  Its most important learned parameter is the
``heat_z × luteal × non-HC`` term: the hidden signal injected by the benchmark.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path

import numpy as np
import pandas as pd


FEATURE_NAMES = [
    "intercept", "age_centered", "bmi_centered", "heat_z", "active_luteal",
    "heat_x_active_luteal",
]

DEFAULT_OUTCOMES = [
    "resting_HR_bpm", "RMSSD_ms", "sleep_efficiency_pct",
    "wrist_skin_temp_dev_C", "sleep_duration_min", "steps",
]


@dataclass
class Metrics:
    mae: float
    rmse: float
    r2: float
    n_rows: int
    n_participants: int


class HeatLutealRegressor:
    """Small ridge regressor with an explicit, inspectable feature design."""

    def __init__(self, ridge_alpha: float = 1e-6) -> None:
        self.ridge_alpha = ridge_alpha
        self.coef_: np.ndarray | None = None

    @staticmethod
    def design_matrix(df: pd.DataFrame) -> np.ndarray:
        luteal = (df["phase"].astype(str) == "luteal").to_numpy(dtype=float)
        active_luteal = luteal * (1.0 - df["hormonal_contraceptive_user"].to_numpy(dtype=float))
        heat = df["heat_z"].to_numpy(dtype=float)
        return np.column_stack([
            np.ones(len(df)),
            df["age_years"].to_numpy(dtype=float) - 30.0,
            df["bmi"].to_numpy(dtype=float) - 25.0,
            heat,
            active_luteal,
            heat * active_luteal,
        ])

    def fit(self, df: pd.DataFrame, outcome: str) -> "HeatLutealRegressor":
        x = self.design_matrix(df)
        y = df[outcome].to_numpy(dtype=float)
        penalty = np.eye(x.shape[1]) * self.ridge_alpha
        penalty[0, 0] = 0.0  # never penalise the intercept
        self.coef_ = np.linalg.solve(x.T @ x + penalty, x.T @ y)
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        if self.coef_ is None:
            raise RuntimeError("Call fit() before predict().")
        return self.design_matrix(df) @ self.coef_

    def interaction_effect(self) -> float:
        if self.coef_ is None:
            raise RuntimeError("Call fit() before reading coefficients.")
        return float(self.coef_[FEATURE_NAMES.index("heat_x_active_luteal")])

    def metrics(self, df: pd.DataFrame, outcome: str) -> Metrics:
        y = df[outcome].to_numpy(dtype=float)
        residual = y - self.predict(df)
        ss_res = float(np.sum(residual ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        return Metrics(
            mae=float(np.mean(np.abs(residual))),
            rmse=float(np.sqrt(np.mean(residual ** 2))),
            r2=float(1.0 - ss_res / ss_tot) if ss_tot else float("nan"),
            n_rows=int(len(df)),
            n_participants=int(df["participant_id"].nunique()),
        )

    def save(self, path: str | Path, outcome: str) -> None:
        if self.coef_ is None:
            raise RuntimeError("Cannot save an unfitted model.")
        Path(path).write_text(json.dumps({
            "model": "HeatLutealRegressor",
            "outcome": outcome,
            "feature_names": FEATURE_NAMES,
            "coefficients": dict(zip(FEATURE_NAMES, map(float, self.coef_))),
            "ridge_alpha": self.ridge_alpha,
            "warning": "Synthetic benchmark only; not for clinical or individual use.",
        }, indent=2) + "\n")


class MultiOutcomeHeatRegressor:
    """Multi-output version of :class:`HeatLutealRegressor`.

    A single feature representation is shared across six wearable outcomes. This
    makes it possible to evaluate both expected hormonal signatures (HR, HRV,
    sleep and skin temperature) and intentionally null distractors (sleep
    duration and steps) using exactly the same participant-safe split.
    """

    def __init__(self, ridge_alpha: float = 1e-6) -> None:
        self.ridge_alpha = ridge_alpha
        self.outcomes: list[str] = []
        self.coef_: np.ndarray | None = None

    def fit(self, df: pd.DataFrame, outcomes: list[str] | None = None) -> "MultiOutcomeHeatRegressor":
        self.outcomes = list(outcomes or DEFAULT_OUTCOMES)
        x = HeatLutealRegressor.design_matrix(df)
        y = df[self.outcomes].to_numpy(dtype=float)
        penalty = np.eye(x.shape[1]) * self.ridge_alpha
        penalty[0, 0] = 0.0
        self.coef_ = np.linalg.solve(x.T @ x + penalty, x.T @ y)
        return self

    def predict(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.coef_ is None:
            raise RuntimeError("Call fit() before predict().")
        return pd.DataFrame(
            HeatLutealRegressor.design_matrix(df) @ self.coef_,
            columns=self.outcomes,
            index=df.index,
        )

    def interaction_effects(self) -> dict[str, float]:
        if self.coef_ is None:
            raise RuntimeError("Call fit() before reading coefficients.")
        row = FEATURE_NAMES.index("heat_x_active_luteal")
        return dict(zip(self.outcomes, map(float, self.coef_[row])))

    def metrics(self, df: pd.DataFrame) -> dict[str, Metrics]:
        pred = self.predict(df)
        result: dict[str, Metrics] = {}
        for outcome in self.outcomes:
            y = df[outcome].to_numpy(dtype=float)
            residual = y - pred[outcome].to_numpy(dtype=float)
            ss_res = float(np.sum(residual ** 2))
            ss_tot = float(np.sum((y - y.mean()) ** 2))
            result[outcome] = Metrics(
                mae=float(np.mean(np.abs(residual))),
                rmse=float(np.sqrt(np.mean(residual ** 2))),
                r2=float(1.0 - ss_res / ss_tot) if ss_tot else float("nan"),
                n_rows=int(len(df)), n_participants=int(df["participant_id"].nunique()),
            )
        return result

    def personalized_metrics(self, df: pd.DataFrame, calibration_days: int = 7) -> dict[str, Metrics]:
        """Score future-day predictions after a short, prior personal baseline.

        The first ``calibration_days`` of observed wearable outcomes estimate a
        participant-specific residual offset. Predictions are then scored only
        on later days. This reflects a realistic wearable workflow and prevents
        a person's stable baseline physiology from being mistaken for a heat or
        cycle effect. It is not usable for a person with no prior measurements.
        """
        if "day_in_study" not in df:
            raise ValueError("personalized_metrics requires day_in_study.")
        calibration_mask = df["day_in_study"].to_numpy() <= calibration_days
        evaluation_mask = ~calibration_mask
        if not calibration_mask.any() or not evaluation_mask.any():
            raise ValueError("Need rows both within and after the calibration window.")

        pred = self.predict(df)
        residuals = df[self.outcomes].subtract(pred)
        offsets = residuals.loc[calibration_mask].groupby(df.loc[calibration_mask, "participant_id"]).mean()
        offset_rows = offsets.reindex(df["participant_id"]).set_axis(df.index)
        adjusted = pred.add(offset_rows, fill_value=0.0)

        result: dict[str, Metrics] = {}
        for outcome in self.outcomes:
            y = df.loc[evaluation_mask, outcome].to_numpy(dtype=float)
            residual = y - adjusted.loc[evaluation_mask, outcome].to_numpy(dtype=float)
            ss_res = float(np.sum(residual ** 2))
            ss_tot = float(np.sum((y - y.mean()) ** 2))
            result[outcome] = Metrics(
                mae=float(np.mean(np.abs(residual))),
                rmse=float(np.sqrt(np.mean(residual ** 2))),
                r2=float(1.0 - ss_res / ss_tot) if ss_tot else float("nan"),
                n_rows=int(evaluation_mask.sum()),
                n_participants=int(df.loc[evaluation_mask, "participant_id"].nunique()),
            )
        return result

    def save(self, path: str | Path) -> None:
        if self.coef_ is None:
            raise RuntimeError("Cannot save an unfitted model.")
        coefficients = {
            outcome: dict(zip(FEATURE_NAMES, map(float, self.coef_[:, i])))
            for i, outcome in enumerate(self.outcomes)
        }
        Path(path).write_text(json.dumps({
            "model": "MultiOutcomeHeatRegressor",
            "outcomes": self.outcomes,
            "feature_names": FEATURE_NAMES,
            "coefficients": coefficients,
            "ridge_alpha": self.ridge_alpha,
            "warning": "Synthetic benchmark only; not for clinical or individual use.",
        }, indent=2) + "\n")


def participant_split(df: pd.DataFrame, test_fraction: float = 0.2, seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Participant-disjoint train/test split to avoid longitudinal leakage."""
    ids = np.array(sorted(df["participant_id"].unique()))
    rng = np.random.default_rng(seed)
    rng.shuffle(ids)
    n_test = max(1, round(len(ids) * test_fraction))
    test_ids = set(ids[:n_test])
    return df[~df["participant_id"].isin(test_ids)].copy(), df[df["participant_id"].isin(test_ids)].copy()


def bootstrap_interaction_ci(
    df: pd.DataFrame, outcome: str, n_bootstrap: int = 40, seed: int = 42,
) -> tuple[float, float]:
    """Participant-level bootstrap CI for the learned interaction coefficient."""
    ids = np.array(df["participant_id"].unique())
    rng = np.random.default_rng(seed)
    estimates: list[float] = []
    for _ in range(n_bootstrap):
        sampled = rng.choice(ids, size=len(ids), replace=True)
        pieces = [df[df["participant_id"] == pid] for pid in sampled]
        sampled_df = pd.concat(pieces, ignore_index=True)
        estimates.append(HeatLutealRegressor().fit(sampled_df, outcome).interaction_effect())
    return tuple(map(float, np.quantile(estimates, [0.025, 0.975])))


def bootstrap_multitask_interaction_ci(
    df: pd.DataFrame, outcomes: list[str] | None = None, n_bootstrap: int = 40, seed: int = 42,
) -> dict[str, tuple[float, float]]:
    """Participant-level bootstrap CIs for every outcome in one resampling loop."""
    target_outcomes = list(outcomes or DEFAULT_OUTCOMES)
    ids = np.array(df["participant_id"].unique())
    rng = np.random.default_rng(seed)
    samples: list[list[float]] = []
    for _ in range(n_bootstrap):
        sampled = rng.choice(ids, size=len(ids), replace=True)
        sampled_df = pd.concat([df[df["participant_id"] == pid] for pid in sampled], ignore_index=True)
        model = MultiOutcomeHeatRegressor().fit(sampled_df, target_outcomes)
        samples.append(list(model.interaction_effects().values()))
    bounds = np.quantile(np.asarray(samples), [0.025, 0.975], axis=0)
    return {outcome: (float(bounds[0, i]), float(bounds[1, i])) for i, outcome in enumerate(target_outcomes)}


def within_participant_interaction_effects(
    df: pd.DataFrame, outcomes: list[str] | None = None,
) -> dict[str, float]:
    """Estimate effects after removing each participant's own baseline.

    This is the appropriate inference layer for longitudinal benchmark tests:
    stable person-specific physiology cannot masquerade as a cycle/heat effect.
    The predictive model above remains population-level so it can score unseen
    participants; this helper is deliberately for causal-style effect checks.
    """
    target_outcomes = list(outcomes or DEFAULT_OUTCOMES)
    x = HeatLutealRegressor.design_matrix(df)[:, 1:]  # omit all-ones intercept
    y = df[target_outcomes].to_numpy(dtype=float)
    for indices in df.groupby("participant_id", sort=False).indices.values():
        x[indices] -= x[indices].mean(axis=0)
        y[indices] -= y[indices].mean(axis=0)
    coef = np.linalg.solve(x.T @ x + 1e-6 * np.eye(x.shape[1]), x.T @ y)
    interaction_row = FEATURE_NAMES[1:].index("heat_x_active_luteal")
    return dict(zip(target_outcomes, map(float, coef[interaction_row])))


def bootstrap_within_participant_interaction_ci(
    df: pd.DataFrame, outcomes: list[str] | None = None, n_bootstrap: int = 40, seed: int = 42,
) -> dict[str, tuple[float, float]]:
    """Participant-resampled CIs using the within-participant estimator."""
    target_outcomes = list(outcomes or DEFAULT_OUTCOMES)
    ids = np.array(df["participant_id"].unique())
    rng = np.random.default_rng(seed)
    samples: list[list[float]] = []
    for _ in range(n_bootstrap):
        sampled = rng.choice(ids, size=len(ids), replace=True)
        blocks = []
        # Assign a unique bootstrap ID on repeated draws, otherwise demeaning
        # would incorrectly join independent copies of the same participant.
        for draw, participant_id in enumerate(sampled):
            block = df[df["participant_id"] == participant_id].copy()
            block["participant_id"] = f"bootstrap_{draw:04d}"
            blocks.append(block)
        sampled_df = pd.concat(blocks, ignore_index=True)
        samples.append(list(within_participant_interaction_effects(sampled_df, target_outcomes).values()))
    bounds = np.quantile(np.asarray(samples), [0.025, 0.975], axis=0)
    return {outcome: (float(bounds[0, i]), float(bounds[1, i])) for i, outcome in enumerate(target_outcomes)}
