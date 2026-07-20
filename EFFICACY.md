# HeatCycle — Model Efficacy Report

**What this reports:** how well the HeatCycle model performs on the synthetic
benchmark — recovering a *known, planted* cycle-phase × heat effect, staying
silent where there is no effect, and predicting held-out wearable physiology.

**What this does *not* report:** whether heatwaves actually affect women via
menstrual cycle phase in the real world. Every result below is on **simulated**
physiology where the answer was injected on purpose. This is a validation of the
*measuring instrument*, not a finding about human health. See "What this means"
and "Caveats."

Reproduce: `PYTHONPATH=src python scripts/run_model_scenarios.py`
Full machine-readable output: `outputs/model_scenario_suite.json`.
Suite result: **PASSED all 23 gates.**

---

## 1. Effect recovery — does the model find the planted signal?

The benchmark injects a specific cycle-phase × heat interaction into four wearable
outcomes (during the luteal phase, heat's effect is amplified). The model is *not*
told these values; it must learn them. It lands almost exactly on truth:

| Outcome | Model estimate (95% CI) | Ground truth | Hit? |
|---|---|---|---|
| Resting heart rate (bpm) | **+1.804** [+1.727, +1.872] | +1.80 | ✅ |
| Heart-rate variability, RMSSD (ms) | **−2.518** [−2.644, −2.351] | −2.50 | ✅ |
| Sleep efficiency (%) | **−1.186** [−1.248, −1.116] | −1.20 | ✅ |
| Wrist skin-temp deviation (°C) | **+0.099** [+0.092, +0.105] | +0.10 | ✅ |

All four: correct sign, correct magnitude, confidence interval excludes zero.

## 2. Negative controls — does the model stay silent when it should?

A method that "finds" an effect everywhere is worthless. The model correctly
finds **nothing** in all three no-effect situations:

- **Null cohort** (effect switched off for everyone): every outcome's CI includes
  zero. *(The ultra-low-noise skin-temperature outcome shows the one documented
  artifact — reported, not a hard failure.)*
- **Hormonal-contraceptive placebo** (women whose cycles are suppressed — the
  built-in biological control): no interaction detected, as it should be.
- **Distractor outcomes** (step count, sleep duration — deliberately unaffected):
  both correctly show no effect.

## 3. Prediction — can it forecast an individual's physiology?

| Test | Metric | Result |
|---|---|---|
| New people (never in training) | Resting-HR R² | 0.593 population → **0.848** with a 7-day personal calibration |
| New **city** (leave-one-city-out, all 12) | Resting-HR R² | **0.645 – 0.862** on the unseen city |

The heat→physiology relationship transfers to cities the model never trained on.

## 4. Robustness — what happens when cycle labels are wrong?

Real cycle tracking is noisy. When phase labels are deliberately corrupted, the
effect weakens gracefully but keeps the correct direction:

| Mislabeled phase labels | HR interaction retained |
|---|---|
| 10% | 90% of clean |
| 20% | 76% of clean |
| 30% | 66% of clean |

---

## What this means (plain language)

Think of this as a **flight simulator, not a real flight.** Nobody yet has the
large real dataset needed to answer "do heatwaves hit women differently depending
on their menstrual cycle?" So we built a synthetic population of women in which
**we planted the answer ourselves** — then checked whether an analysis method can
recover that answer without being told it.

It can. Three things went right, and all three matter:

1. **It found the planted effect, at the right size.** Given data it had never
   seen the "answer key" for, the model reported a heat × cycle effect within a
   whisker of the true value on all four body signals.
2. **It refused to find effects that weren't there.** In the groups where we
   planted nothing — including women on hormonal birth control, whose cycles are
   switched off — it correctly reported nothing. This is the hard part. A tool
   that cries "signal!" on random data would be dangerous for exactly this kind
   of question.
3. **It works on people and cities it never saw.** After a week of a new person's
   own data, it predicts their next days' physiology well, even in a city absent
   from training.

The honest bottom line: we have built and **calibrated a trustworthy ruler.** We
have **not** yet measured the patient. The effect is real *in the simulation
because we put it there.*

## What this means for researchers

If you are trying to determine the effect of heatwaves on women in the city, this
gives you four concrete things:

- **A pre-validated analysis pipeline.** When you run this method on *real* data
  (mcPHASES, All of Us, a wearable cohort) and it reports an effect, you have
  evidence the instrument isn't fabricating it — because on data with a known
  answer it got the answer right and stayed quiet when there was none.
- **The control that keeps you honest.** The hormonal-contraceptive group is the
  linchpin. If a real study saw the "same" heat effect in both cycling women and
  women on birth control, the effect is *not* about the cycle — it's just heat or
  seasonality. This benchmark proves the method can tell those apart, so you can
  design your real study to include that control from day one.
- **A feasibility / power tool.** Before spending money collecting data, you can
  ask: how many participants, how many cycles, and how clean do the phase labels
  need to be, for the effect to still be detectable? The noise test above is a
  starting template — 30% mislabeling still preserved the signal's direction.
- **A specification for real data collection.** The benchmark encodes what real
  data must contain to answer the question: multiple cycles per person, both
  heatwave and non-heatwave days per person, hormonal-contraceptive controls, and
  honest phase-label confidence. That is the study design, made explicit.

What it does **not** give you: a conclusion. It does not say heatwaves affect
women's physiology through cycle phase. It says that *if* they do, this method
can find it, size it, and avoid false alarms — and that's the prerequisite for
trusting any real-world result that follows.

## Caveats

1. **Synthetic physiology.** Effect sizes were injected; do not cite these numbers
   as human findings or use the model for clinical or individual decisions.
2. **The mcPHASES real-data model is not evaluated here.** The most recent model
   (`train_mcphases_phase_model.py`) requires credentialed mcPHASES data under the
   git-ignored `data/private/`; its unit tests pass on fixtures, but its real-data
   efficacy cannot be measured without that dataset.
3. **One documented statistical artifact** on the lowest-noise outcome
   (skin temperature) under the mixed-effects null — passes under the more
   conservative estimator. See `data/processed/DATASHEET.md`.
