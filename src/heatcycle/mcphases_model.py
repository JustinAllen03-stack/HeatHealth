"""Private real-data model utilities for an authorized mcPHASES download.

This research model uses only prior wearable history to forecast the next
recorded cycle-phase label. It is not a diagnosis, fertility predictor, or
health recommendation. Derived artifacts must remain in ``data/private``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


PHASE_ORDER = ("Menstrual", "Follicular", "Fertility", "Luteal")
RAW_FEATURES = (
    "resting_hr_bpm", "rmssd_ms", "wrist_temp_deviation_c", "sleep_score",
    "deep_sleep_min", "sleep_restlessness",
)
MODEL_FEATURES = tuple(f"{feature}_{suffix}" for feature in RAW_FEATURES for suffix in ("lag1", "prior7_z")) + ("previous_phase_run_length",)
PHASE_LAG_FEATURES = tuple(f"previous_phase_is_{phase.lower()}" for phase in PHASE_ORDER)
ALL_MODEL_FEATURES = MODEL_FEATURES + PHASE_LAG_FEATURES


class McphasesDataError(ValueError):
    """The authorized download is incomplete or structurally unsafe."""


def _dataset_root(root: str | Path) -> Path:
    base = Path(root)
    if (base / "hormones_and_selfreport.csv").exists():
        return base
    matches = list(base.rglob("hormones_and_selfreport.csv")) if base.exists() else []
    if len(matches) != 1:
        raise McphasesDataError("Could not find exactly one mcPHASES download under the specified root.")
    return matches[0].parent


def _daily_median(path: Path, fields: dict[str, str], valid: dict[str, tuple[float | None, float | None]]) -> pd.DataFrame:
    """Explicitly aggregate high-frequency source measurements by participant/day."""
    frame = pd.read_csv(path, usecols=["id", "day_in_study", *fields.values()])
    frame = frame.rename(columns={"id": "participant_id", **{source: target for target, source in fields.items()}})
    frame["participant_id"] = frame["participant_id"].astype(str)
    frame["day_in_study"] = pd.to_numeric(frame["day_in_study"], errors="coerce")
    for name, (lower, upper) in valid.items():
        values = pd.to_numeric(frame[name], errors="coerce")
        if lower is not None:
            values = values.where(values >= lower)
        if upper is not None:
            values = values.where(values <= upper)
        frame[name] = values
    return frame.groupby(["participant_id", "day_in_study"], as_index=False)[list(fields)].median()


def build_mcphases_wearable_table(root: str | Path) -> pd.DataFrame:
    """Join phase labels to daily median wearable features without arbitrary samples."""
    base = _dataset_root(root)
    labels = pd.read_csv(base / "hormones_and_selfreport.csv", usecols=["id", "day_in_study", "phase"])
    labels = labels.rename(columns={"id": "participant_id"})
    labels["participant_id"] = labels["participant_id"].astype(str)
    labels["day_in_study"] = pd.to_numeric(labels["day_in_study"], errors="coerce")
    if labels.duplicated(["participant_id", "day_in_study"]).any():
        raise McphasesDataError("Phase labels are not unique by participant/day.")
    labels["phase"] = labels["phase"].astype("string").str.strip().str.title()
    labels.loc[~labels["phase"].isin(PHASE_ORDER), "phase"] = pd.NA
    sources = [
        _daily_median(base / "resting_heart_rate.csv", {"resting_hr_bpm": "value"}, {"resting_hr_bpm": (25, 180)}),
        _daily_median(base / "heart_rate_variability_details.csv", {"rmssd_ms": "rmssd"}, {"rmssd_ms": (1, 250)}),
        _daily_median(base / "wrist_temperature.csv", {"wrist_temp_deviation_c": "temperature_diff_from_baseline"}, {"wrist_temp_deviation_c": (-10, 10)}),
        _daily_median(base / "sleep_score.csv", {
            "sleep_score": "overall_score", "deep_sleep_min": "deep_sleep_in_minutes", "sleep_restlessness": "restlessness",
        }, {"sleep_score": (0, 100), "deep_sleep_min": (0, 720), "sleep_restlessness": (0, 1)}),
    ]
    daily = labels
    for source in sources:
        daily = daily.merge(source, on=["participant_id", "day_in_study"], how="left", validate="one_to_one")
    return daily.sort_values(["participant_id", "day_in_study"]).reset_index(drop=True)


def make_prior_history_features(daily: pd.DataFrame, min_history_days: int = 7) -> pd.DataFrame:
    """Add lag-one and prior-seven-day personal features; never use future data."""
    required = {"participant_id", "day_in_study", "phase", *RAW_FEATURES}
    missing = required - set(daily.columns)
    if missing:
        raise McphasesDataError(f"Daily table missing columns: {sorted(missing)}")
    result = daily.sort_values(["participant_id", "day_in_study"]).copy()
    # A previously logged phase is valid at prediction time. It is deliberately
    # shifted one day so the target-day label can never leak into its forecast.
    result["previous_phase"] = result.groupby("participant_id", sort=False)["phase"].shift(1)
    # Count how long the *previously known* phase has persisted.  This is a
    # valid temporal feature at day t and helps distinguish an early from a
    # late stage of a phase without seeing today's label.
    def prior_run_length(phases: pd.Series) -> pd.Series:
        previous = phases.shift(1)
        starts = previous.ne(previous.shift()).fillna(True)
        return previous.groupby(starts.cumsum()).cumcount().add(1).where(previous.notna())
    result["previous_phase_run_length"] = result.groupby("participant_id", sort=False)["phase"].transform(prior_run_length).clip(upper=21)
    for feature in RAW_FEATURES:
        prior = result.groupby("participant_id", sort=False)[feature].shift(1)
        mean = prior.groupby(result["participant_id"], sort=False).transform(lambda s: s.rolling(7, min_periods=min_history_days).mean())
        std = prior.groupby(result["participant_id"], sort=False).transform(lambda s: s.rolling(7, min_periods=min_history_days).std(ddof=0))
        result[f"{feature}_lag1"] = prior
        result[f"{feature}_prior7_z"] = (prior - mean) / std.replace(0, np.nan)
    return result


def participant_split(daily: pd.DataFrame, test_fraction: float = 0.2, seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame]:
    ids = np.asarray(sorted(daily["participant_id"].astype(str).unique()))
    if len(ids) < 2:
        raise McphasesDataError("At least two participants are required for holdout validation.")
    rng = np.random.default_rng(seed)
    rng.shuffle(ids)
    test_ids = set(ids[:max(1, round(len(ids) * test_fraction))])
    return daily[~daily["participant_id"].isin(test_ids)].copy(), daily[daily["participant_id"].isin(test_ids)].copy()


@dataclass
class PhaseMetrics:
    accuracy: float
    balanced_accuracy: float
    macro_f1: float
    n_rows: int
    n_participants: int
    majority_class_accuracy: float
    previous_phase_accuracy: float


def _phase_metrics(df: pd.DataFrame, predicted: np.ndarray, majority_phase: str) -> PhaseMetrics:
    scored = df.dropna(subset=["phase"])
    truth = scored["phase"].astype(str).to_numpy()
    recalls, f1s = [], []
    for phase in PHASE_ORDER:
        actual, chosen = truth == phase, predicted == phase
        tp = int(np.sum(actual & chosen))
        precision, recall = tp / max(1, int(chosen.sum())), tp / max(1, int(actual.sum()))
        recalls.append(recall)
        f1s.append(2 * precision * recall / max(1e-12, precision + recall))
    previous = scored["previous_phase"].astype("string").to_numpy()
    available = pd.notna(previous)
    previous_accuracy = float(np.mean(previous[available] == truth[available])) if available.any() else float("nan")
    return PhaseMetrics(float(np.mean(predicted == truth)), float(np.mean(recalls)), float(np.mean(f1s)), int(len(scored)), int(scored["participant_id"].nunique()), float(np.mean(truth == majority_phase)), previous_accuracy)


class WearablePhaseClassifier:
    """Auditable, class-balanced softmax model implemented with numpy."""

    def __init__(self, learning_rate: float = 0.15, epochs: int = 800, ridge_alpha: float = 0.02, class_balanced: bool = False) -> None:
        self.learning_rate, self.epochs, self.ridge_alpha, self.class_balanced = learning_rate, epochs, ridge_alpha, class_balanced
        self.means_: np.ndarray | None = None
        self.scales_: np.ndarray | None = None
        self.weights_: np.ndarray | None = None
        self.majority_phase_: str | None = None

    def _x(self, df: pd.DataFrame, fit: bool = False) -> np.ndarray:
        x = df.loc[:, MODEL_FEATURES].to_numpy(dtype=float)
        previous = df["previous_phase"].astype("string")
        phase_x = np.column_stack([(previous == phase).to_numpy(dtype=float) for phase in PHASE_ORDER])
        x = np.column_stack([x, phase_x])
        if fit:
            self.means_ = np.nanmean(x, axis=0)
            self.means_ = np.where(np.isfinite(self.means_), self.means_, 0.0)
            x = np.where(np.isfinite(x), x, self.means_)
            self.scales_ = np.where(np.std(x, axis=0) > 1e-8, np.std(x, axis=0), 1.0)
        if self.means_ is None or self.scales_ is None:
            raise RuntimeError("Call fit() before prediction.")
        x = np.where(np.isfinite(x), x, self.means_)
        return np.column_stack([np.ones(len(x)), (x - self.means_) / self.scales_])

    @staticmethod
    def _softmax(logits: np.ndarray) -> np.ndarray:
        z = logits - logits.max(axis=1, keepdims=True)
        exp = np.exp(z)
        return exp / exp.sum(axis=1, keepdims=True)

    def fit(self, df: pd.DataFrame) -> "WearablePhaseClassifier":
        train = df.dropna(subset=["phase"]).copy()
        x, y = self._x(train, fit=True), train["phase"].astype(str).to_numpy()
        targets = np.asarray(PHASE_ORDER)
        encoded = (y[:, None] == targets).astype(float)
        if not encoded.any(axis=0).all():
            raise McphasesDataError(f"Training split lacks phase classes: {targets[~encoded.any(axis=0)].tolist()}")
        weights = np.zeros((x.shape[1], len(targets)))
        class_weight = len(y) / (len(targets) * encoded.sum(axis=0)) if self.class_balanced else np.ones(len(targets))
        for _ in range(self.epochs):
            error = (self._softmax(x @ weights) - encoded) * class_weight[np.newaxis, :]
            gradient = x.T @ error / len(x)
            gradient[1:] += self.ridge_alpha * weights[1:]
            weights -= self.learning_rate * gradient
        self.weights_ = weights
        self.majority_phase_ = str(train["phase"].value_counts().idxmax())
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        if self.weights_ is None:
            raise RuntimeError("Call fit() before prediction.")
        return np.asarray(PHASE_ORDER)[np.argmax(self._x(df) @ self.weights_, axis=1)]

    def metrics(self, df: pd.DataFrame) -> PhaseMetrics:
        scored = df.dropna(subset=["phase"])
        if scored.empty or self.majority_phase_ is None:
            raise McphasesDataError("No labelled rows available for evaluation.")
        return _phase_metrics(scored, self.predict(scored), self.majority_phase_)


class PhaseTransitionModel:
    """Data-driven phase-transition baseline conditioned on prior run length.

    It learns only from prior documented phases. This deliberately simple model
    is a strong comparator for any wearable-feature AI candidate.
    """

    def __init__(self, max_run_days: int = 14) -> None:
        self.max_run_days = max_run_days
        self.transitions_: dict[tuple[str, int], str] = {}
        self.fallbacks_: dict[str, str] = {}
        self.majority_phase_: str | None = None

    def fit(self, df: pd.DataFrame) -> "PhaseTransitionModel":
        train = df.dropna(subset=["phase", "previous_phase", "previous_phase_run_length"]).copy()
        if train.empty:
            raise McphasesDataError("No prior-phase rows available for temporal model training.")
        train["run_bin"] = train["previous_phase_run_length"].clip(upper=self.max_run_days).astype(int)
        self.transitions_ = {
            (str(previous), int(run)): str(targets.value_counts().idxmax())
            for (previous, run), targets in train.groupby(["previous_phase", "run_bin"])["phase"]
        }
        self.fallbacks_ = {str(previous): str(targets.value_counts().idxmax()) for previous, targets in train.groupby("previous_phase")["phase"]}
        self.majority_phase_ = str(train["phase"].value_counts().idxmax())
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        if self.majority_phase_ is None:
            raise RuntimeError("Call fit() before prediction.")
        predictions = []
        for row in df.itertuples(index=False):
            previous = getattr(row, "previous_phase")
            run_length = getattr(row, "previous_phase_run_length")
            if pd.isna(previous) or pd.isna(run_length):
                predictions.append(self.majority_phase_)
                continue
            key = (str(previous), int(min(run_length, self.max_run_days)))
            predictions.append(self.transitions_.get(key, self.fallbacks_.get(str(previous), self.majority_phase_)))
        return np.asarray(predictions)

    def metrics(self, df: pd.DataFrame) -> PhaseMetrics:
        scored = df.dropna(subset=["phase"])
        if scored.empty or self.majority_phase_ is None:
            raise McphasesDataError("No labelled rows available for evaluation.")
        return _phase_metrics(scored, self.predict(scored), self.majority_phase_)


def private_validation_report(train: pd.DataFrame, test: pd.DataFrame, wearable_model: WearablePhaseClassifier, temporal_model: PhaseTransitionModel) -> dict:
    wearable_metrics = wearable_model.metrics(test)
    temporal_metrics = temporal_model.metrics(test)
    selected = "temporal_transition" if temporal_metrics.accuracy >= wearable_metrics.accuracy else "wearable_softmax_candidate"
    selected_metrics = temporal_metrics if selected == "temporal_transition" else wearable_metrics
    improves_over_temporal_baseline = selected_metrics.accuracy > selected_metrics.previous_phase_accuracy + 0.01
    return {
        "purpose": "Research validation of prior-wearable-history cycle-phase forecasting; not clinical use.",
        "data": "Authorized mcPHASES local download; all participant-level source and artifacts remain private.",
        "target": "Next recorded study-day phase label",
        "input_timing": "Wearable readings and an optionally logged phase through the previous day, with a seven-day personal baseline where available.",
        "split": "Participant-disjoint 80/20 holdout", "feature_count": len(ALL_MODEL_FEATURES),
        "train_rows": int(len(train)), "train_participants": int(train["participant_id"].nunique()),
        "test_rows": selected_metrics.n_rows, "test_participants": selected_metrics.n_participants,
        "candidate_metrics": {"wearable_softmax": wearable_metrics.__dict__, "temporal_transition": temporal_metrics.__dict__},
        "research_deployment_gate": {
            "criterion": "Holdout accuracy must exceed the previous-phase temporal baseline by at least 0.01.",
            "passed": improves_over_temporal_baseline,
            "selected_model": selected,
            "decision": "candidate model" if improves_over_temporal_baseline else "retain the previous-phase baseline; do not claim an improvement",
        },
        "interpretation": "The wearable softmax candidate must beat the temporal transition comparator before it is called an AI improvement. This small cohort is a feasibility check, not medical evidence.",
    }
