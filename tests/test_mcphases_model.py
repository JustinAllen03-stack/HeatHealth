import pandas as pd

from heatcycle.mcphases_model import ALL_MODEL_FEATURES, PhaseTransitionModel, RAW_FEATURES, WearablePhaseClassifier, make_prior_history_features, participant_split


def _daily_rows() -> pd.DataFrame:
    rows, phases = [], ["Menstrual", "Follicular", "Fertility", "Luteal"]
    for participant in range(5):
        for day in range(1, 25):
            phase = phases[(day - 1) % 4]
            value = float(phases.index(phase) + participant)
            rows.append({"participant_id": str(participant), "day_in_study": day, "phase": phase, **{name: value + i for i, name in enumerate(RAW_FEATURES)}})
    return pd.DataFrame(rows)


def test_history_features_are_strictly_prior_day():
    featured = make_prior_history_features(_daily_rows(), min_history_days=3)
    first = featured[(featured.participant_id == "0") & (featured.day_in_study == 1)].iloc[0]
    second = featured[(featured.participant_id == "0") & (featured.day_in_study == 2)].iloc[0]
    assert pd.isna(first["resting_hr_bpm_lag1"])
    assert second["resting_hr_bpm_lag1"] == 0.0
    assert set(ALL_MODEL_FEATURES[:-4]).issubset(featured.columns)
    assert pd.isna(first["previous_phase"])
    assert second["previous_phase"] == "Menstrual"
    assert second["previous_phase_run_length"] == 1


def test_participant_split_and_classifier_are_disjoint():
    featured = make_prior_history_features(_daily_rows(), min_history_days=3)
    train, test = participant_split(featured, test_fraction=0.4, seed=1)
    assert set(train.participant_id).isdisjoint(set(test.participant_id))
    wearable = WearablePhaseClassifier(epochs=60).fit(train).metrics(test)
    temporal = PhaseTransitionModel().fit(train).metrics(test)
    assert 0 <= wearable.accuracy <= 1
    assert 0 <= temporal.accuracy <= 1
    assert temporal.n_participants == test.participant_id.nunique()
