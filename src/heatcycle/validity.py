"""Validity tests for the synthetic cohort — the benchmark's definition of "valid".

Three tests, straight from the project spec. All fit the same mixed-effects model

    outcome ~ heat_z * luteal   with a random intercept per participant

and inspect the ``heat_z:luteal`` interaction coefficient — the injected signal.

1. Recovery : on the positive cohort (non-HC), the interaction is recovered with
              the right sign and a 95% CI that excludes zero.
2. Null     : on the null cohort, the 95% CI includes zero.
3. HC       : on HC users within the positive cohort, the 95% CI includes zero.

A data-generating process is "valid for the model we're trying to make" iff all
three pass. See ``cohort.EFFECTS`` for the ground-truth coefficients.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf


@dataclass
class InteractionResult:
    outcome: str
    coef: float
    ci_low: float
    ci_high: float
    ci_excludes_zero: bool
    n_obs: int
    n_groups: int

    def __str__(self) -> str:
        star = "excludes 0" if self.ci_excludes_zero else "includes 0"
        return (f"{self.outcome:22s} interaction={self.coef:+.3f} "
                f"[{self.ci_low:+.3f}, {self.ci_high:+.3f}] ({star}; "
                f"n={self.n_obs}, groups={self.n_groups})")


def fit_interaction(
    df: pd.DataFrame,
    outcome: str,
    heat_col: str = "heat_z",
    group_col: str = "participant_id",
) -> InteractionResult:
    """Fit outcome ~ heat_z * luteal + (1|participant) and return the interaction."""
    d = df.copy()
    d["luteal"] = (d["phase"] == "luteal").astype(float)
    d = d.dropna(subset=[outcome, heat_col, "luteal", group_col])
    model = smf.mixedlm(f"{outcome} ~ {heat_col} * luteal", d, groups=d[group_col])
    fit = model.fit(method="lbfgs", maxiter=200, disp=False)
    term = f"{heat_col}:luteal"
    coef = fit.params[term]
    ci = fit.conf_int().loc[term]
    lo, hi = float(ci[0]), float(ci[1])
    return InteractionResult(
        outcome=outcome, coef=float(coef), ci_low=lo, ci_high=hi,
        ci_excludes_zero=(lo > 0) or (hi < 0),
        n_obs=int(d.shape[0]), n_groups=int(d[group_col].nunique()),
    )


def recovery_test(positive: pd.DataFrame, outcome: str = "resting_HR_bpm") -> InteractionResult:
    """Interaction must be recovered (CI excludes 0) among non-HC in the positive cohort."""
    sub = positive[positive["hormonal_contraceptive_user"] == 0]
    return fit_interaction(sub, outcome)


def null_test(null: pd.DataFrame, outcome: str = "resting_HR_bpm") -> InteractionResult:
    """Interaction must be absent (CI includes 0) in the null cohort."""
    return fit_interaction(null, outcome)


def hc_subgroup_test(positive: pd.DataFrame, outcome: str = "resting_HR_bpm") -> InteractionResult:
    """Interaction must be absent (CI includes 0) among HC users in the positive cohort."""
    sub = positive[positive["hormonal_contraceptive_user"] == 1]
    return fit_interaction(sub, outcome)


def run_all(
    positive: pd.DataFrame,
    null: pd.DataFrame,
    outcome: str = "resting_HR_bpm",
    expected_sign: int | None = None,
) -> dict[str, tuple[InteractionResult, bool]]:
    """Run all three tests. Returns {name: (result, passed)}.

    Recovery passes when the CI excludes zero and — if ``expected_sign`` is given
    (+1 / -1) — the coefficient has that sign. The injected effect is negative for
    some outcomes (HRV, sleep), so a fixed positive check would be wrong.
    """
    rec = recovery_test(positive, outcome)
    nul = null_test(null, outcome)
    hc = hc_subgroup_test(positive, outcome)
    rec_ok = rec.ci_excludes_zero and (
        expected_sign is None or np.sign(rec.coef) == np.sign(expected_sign)
    )
    return {
        "recovery": (rec, rec_ok),
        "null": (nul, not nul.ci_excludes_zero),
        "hc_subgroup": (hc, not hc.ci_excludes_zero),
    }
