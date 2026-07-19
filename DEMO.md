# HeatCycle — Demo run-of-show

The 3-minute pitch has two live interactive moments. This is the operator's
card for hitting both cleanly. Everything here is real and runs against the
shipped pipeline — nothing is faked.

---

## One-time setup (do this before the event, needs network once)

```bash
cd hackathon
python3 -m venv .venv && source .venv/bin/activate
pip install -U pip
pip install -e ".[test]"          # backend + pytest

cd frontend && bun install && cd ..  # frontend deps
```

## Right before you present (on the venue machine, ~2 min ahead)

1. **Activate the env and WARM IT UP.** The first eval run pays a one-time
   import cost (~30 s cold). Warm runs are ~2 s — which is what the script
   promises. Always do one throwaway run first:

   ```bash
   source .venv/bin/activate
   python scripts/run_eval.py >/dev/null   # warm-up, discard output
   ```

2. **Start the site and leave it running** in a second terminal:

   ```bash
   cd frontend && bun run dev              # http://localhost:8080
   ```

3. Open the browser to **http://localhost:8080/#how-it-works** and leave it on
   **Step 1 · Real weather** (the default). Have your terminal on the other
   screen/tab, cleared, cwd = repo root, venv active.

---

## Beat 2 — Live code proof (terminal)

Type it live, don't paste:

```bash
python scripts/run_eval.py
```

The table prints in ~1 s, cleanly (warnings are suppressed) and in color:

- **PASS** rows are green.
- The one **FAIL** — `wrist_skin_temp_dev_C`, null column — is amber, coef and
  verdict both highlighted so the eye lands on it. Point at it; don't skip it.
- Bottom line: green ✓ that the canonical outcome (`resting_HR_bpm`) passes all
  three tests.

The columns map to your narration: **recovery** (finds the hidden effect) ·
**null** (finds nothing when there's nothing) · **hc** (negative control).

> If you ever need clean, copy-pasteable text (piping to a file, no color),
> the ANSI color auto-disables when output isn't a terminal, and
> `python scripts/run_eval.py --out eval_report.md` writes the plain Markdown.

## Beat 3 — The one visual moment (browser)

Switch to the browser and go to section **01 · How it works** (sidebar) — **The
Proving Ground**. It's one interactive panel that builds the whole experiment in
four steps. Advance with the **Next** button, **→**, or **Space**; jump to any
step with keys **1–4**.

- **Step 1 · Real weather** — 12 real US cities drop onto the map (ERA5,
  2020–2025). *"We start with real weather. Nothing invented yet."*
- **Step 2 · Heatwave days** — a Phoenix calendar sweeps and the dangerous days
  light up amber. *"Each city judged against its own normal — ~2–4% of days."*
- **Step 3 · Synthetic cohort** — 300 dots materialize out of real CDC
  demographic bars. *"Make-believe people, built honestly — and we plant one
  known effect, so we always have an answer key."*
- **Step 4 · The proof** — the payoff (below).

**Step 4 is the money moment.** Each bar grows to hit its dashed **planted**
marker → **SIGNAL DETECTED · 4 of 4** (green “found it”). Then flip to null data:

| Action | Key / control |
|---|---|
| Hidden-effect data | **E** or **Hidden effect** |
| Null data (collapse) | **N** or **Nothing hidden** |
| Flip either direction | **T** |
| Step / jump / auto | **→** · **Space** · **1–4** · **P** |

On flip to null, every bar **collapses to zero** and the readout goes **NOTHING
DETECTED · 3 of 4 stayed silent**. **One bar — Skin temperature — keeps a faint
amber “faint flag”** (+0.008 °C), with the plain line that it's a known
small-sample quirk we show rather than hide. Same artifact you flagged in the
terminal, made visual.

That's the line: *"not ‘trust our number’ — watch the alarm go quiet when it's
supposed to."*

> **Booth / hands-free:** the **Auto** button (or **P**) walks the four steps and
> flips the proof on its own while you talk to judges at the table. Any key or
> click takes back manual control.
>
> **The stats didn't go away** — they moved to **03 · The details** as a
> collapsed “Show the raw estimator” panel (forest plots, β · 95% CI, the
> formula). The dense per-sensor validity cards live at **04 · The four
> sensors**. Open either only if a technical judge asks.

## Beat 4 — Foundation value

Scroll to **06 · Get the data** (sidebar) or switch to the GitHub tab. Code MIT,
data CC BY 4.0, datasheet + eval report linked.

---

## If something goes wrong

- **`command not found: python`** — the venv isn't active. Run
  `source .venv/bin/activate`. (Outside the venv the machine only has
  `python3`.)
- **Eval takes ~30 s** — you skipped the warm-up run. Do the throwaway run once;
  every run after is ~2 s.
- **Site won't load** — confirm `bun run dev` is still running and you're on
  `http://localhost:8080`.
- **Keys do nothing** — the Proving Ground only listens while it's on screen.
  Scroll it into view (or just use the on-panel buttons). Keys: **→/Space/1–4**
  step, **E/N/T** flip the proof, **P** auto.
- **Open `http://localhost:8080/#how-it-works`** to land directly on the
  Proving Ground.
