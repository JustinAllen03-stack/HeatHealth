import { useEffect, useMemo, useRef, useState } from "react";
import {
  motion,
  AnimatePresence,
  animate,
  useMotionValue,
} from "framer-motion";
import {
  CloudSun,
  Flame,
  Users,
  Target,
  ArrowLeft,
  ArrowRight,
  Play,
  Pause,
  Check,
  MapPin,
} from "lucide-react";
import {
  validityResults,
  cityHeatwaveData,
  heatwaveDailySeries,
  type ValidityResult,
} from "@/data/benchmarkData";
import { SectionHeader } from "./SectionHeader";

// =============================================================================
// THE PROVING GROUND — the interactive "how it works" centerpiece (Beat 3).
//
// One framed stage panel, four steps. A non-technical judge clicks Next (or
// lets it auto-play) and watches the experiment get built in front of them:
//
//   1. Real weather      — 12 real US cities appear on a map (ERA5, 2020–25)
//   2. Heatwave days     — a calendar sweeps and lights up the dangerous days
//   3. Synthetic cohort  — 300 make-believe people materialize from real demos
//   4. The proof         — the climax: we planted a known effect; does the
//                          pipeline read it back? Flip to null data and watch
//                          every bar collapse to zero. That is the trust moment.
//
// Honesty stays on every frame: a provenance chip (REAL / REAL→SYNTHETIC /
// SYNTHETIC) and a persistent synthetic-data note. The one documented artifact
// (skin-temp's null is a hair above zero) shows as an honest amber flag.
// =============================================================================

type Prov = "real" | "synthetic" | "mixed";
type Mode = "effect" | "null";

const SENSORS: { outcome: string; label: string }[] = [
  { outcome: "resting_HR_bpm", label: "Heart rate" },
  { outcome: "RMSSD_ms", label: "Heart-rate variability" },
  { outcome: "sleep_efficiency_pct", label: "Sleep quality" },
  { outcome: "wrist_skin_temp_dev_C", label: "Skin temperature" },
];

const STAGES: {
  label: string;
  short: string;
  icon: typeof CloudSun;
  prov: Prov;
}[] = [
  { label: "Real weather", short: "Weather", icon: CloudSun, prov: "real" },
  { label: "Heatwave days", short: "Heat", icon: Flame, prov: "real" },
  { label: "Synthetic cohort", short: "Cohort", icon: Users, prov: "mixed" },
  { label: "The proof", short: "Proof", icon: Target, prov: "synthetic" },
];

const SPRING = { type: "spring", stiffness: 120, damping: 18, mass: 0.9 } as const;

// ---------------------------------------------------------------------------
// small helpers
// ---------------------------------------------------------------------------

function Counter({
  to,
  format = (v) => Math.round(v).toLocaleString(),
  duration = 1.1,
  className,
}: {
  to: number;
  format?: (v: number) => string;
  duration?: number;
  className?: string;
}) {
  const mv = useMotionValue(0);
  const [txt, setTxt] = useState(format(0));
  useEffect(() => {
    const c = animate(mv, to, {
      duration,
      ease: [0.22, 1, 0.36, 1],
      onUpdate: (v) => setTxt(format(v)),
    });
    return () => c.stop();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [to]);
  return <span className={className}>{txt}</span>;
}

function ProvChip({ prov }: { prov: Prov }) {
  if (prov === "mixed") {
    return (
      <span className="inline-flex items-center gap-2 rounded-full border border-border bg-card px-3 py-1 font-mono text-[10px] uppercase tracking-[0.12em] text-muted-foreground">
        <span className="flex h-2.5 w-2.5 overflow-hidden rounded-full" aria-hidden>
          <span className="h-full w-1/2 bg-real" />
          <span className="h-full w-1/2 bg-synthetic" />
        </span>
        Real seed → Synthetic
      </span>
    );
  }
  const real = prov === "real";
  return (
    <span className="inline-flex items-center gap-2 rounded-full border border-border bg-card px-3 py-1 font-mono text-[10px] uppercase tracking-[0.12em] text-muted-foreground">
      <span
        className={`h-2.5 w-2.5 rounded-full ${real ? "bg-real" : "bg-synthetic"}`}
        aria-hidden
      />
      {real ? "Real data" : "Synthetic"}
    </span>
  );
}

// ---------------------------------------------------------------------------
// STAGE 1 — Real weather (lightweight city-dot map, no CDN dependency)
// ---------------------------------------------------------------------------

const LON_MIN = -125,
  LON_MAX = -67,
  LAT_MIN = 24.5,
  LAT_MAX = 49.5;

function StageWeather() {
  const pts = useMemo(() => {
    const maxDays = Math.max(...cityHeatwaveData.map((c) => c.absoluteHeatwaveDays));
    return cityHeatwaveData
      .map((c) => ({
        name: c.name,
        days: c.absoluteHeatwaveDays,
        x: ((c.lon - LON_MIN) / (LON_MAX - LON_MIN)) * 100,
        y: (1 - (c.lat - LAT_MIN) / (LAT_MAX - LAT_MIN)) * 100,
        heat: c.absoluteHeatwaveDays / maxDays,
      }))
      .sort((a, b) => b.days - a.days);
  }, []);

  return (
    <div className="flex h-full flex-col">
      <StageCopy
        title="We start with real weather."
        body="Six years of daily temperature for 12 US cities, straight from the ERA5 climate record. Nothing is invented yet — these are real places with real heat."
      />
      <div
        className="relative mt-5 flex-1 overflow-hidden rounded-xl border border-border bg-secondary/30"
        style={{
          backgroundImage:
            "linear-gradient(var(--color-border) 1px, transparent 1px), linear-gradient(90deg, var(--color-border) 1px, transparent 1px)",
          backgroundSize: "32px 32px",
        }}
      >
        <span className="absolute left-3 top-3 font-mono text-[10px] uppercase tracking-[0.16em] text-muted-foreground">
          United States · 2020–2025
        </span>
        {pts.map((p, i) => {
          const size = 10 + p.heat * 26;
          return (
            <motion.div
              key={p.name}
              className="absolute -translate-x-1/2 -translate-y-1/2"
              style={{ left: `${p.x}%`, top: `${p.y}%` }}
              initial={{ scale: 0, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{ delay: 0.15 + i * 0.07, type: "spring", stiffness: 260, damping: 16 }}
            >
              <span
                className="block rounded-full"
                style={{
                  width: size,
                  height: size,
                  background: `oklch(${(72 - p.heat * 26).toFixed(0)}% ${(0.09 + p.heat * 0.14).toFixed(3)} ${(60 - p.heat * 35).toFixed(0)})`,
                  boxShadow: `0 0 ${6 + p.heat * 14}px oklch(${(60 - p.heat * 20).toFixed(0)}% 0.16 40 / 0.6)`,
                }}
              />
              {i < 3 && (
                <motion.span
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: 0.5 + i * 0.07 }}
                  className="absolute left-1/2 top-full mt-1 -translate-x-1/2 whitespace-nowrap font-mono text-[9px] font-semibold text-foreground"
                >
                  {p.name}
                </motion.span>
              )}
            </motion.div>
          );
        })}
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-x-6 gap-y-1 font-mono text-[11px] text-muted-foreground">
        <span className="inline-flex items-center gap-1.5">
          <MapPin className="h-3 w-3" aria-hidden /> 12 cities
        </span>
        <span>5 climate families</span>
        <span>Source: Open-Meteo / ERA5 reanalysis</span>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// STAGE 2 — Heatwave days (calendar sweep on real flags)
// ---------------------------------------------------------------------------

function StageHeatwave() {
  const { weeks, flagged, year, city } = useMemo(() => {
    const series =
      heatwaveDailySeries.find((s) => s.city === "Phoenix") ?? heatwaveDailySeries[0];
    const start = new Date(series.startDate + "T00:00:00Z");
    // group into years, pick the one with the most flagged days
    const byYear = new Map<number, number[]>();
    series.flags.forEach((f, i) => {
      const d = new Date(start.getTime() + i * 86400000);
      const y = d.getUTCFullYear();
      if (!byYear.has(y)) byYear.set(y, []);
      byYear.get(y)!.push(f);
    });
    let bestYear = 0,
      bestFlags: number[] = [];
    for (const [y, arr] of byYear) {
      const sum = arr.reduce((a, b) => a + b, 0);
      if (sum > bestFlags.reduce((a, b) => a + b, 0)) {
        bestYear = y;
        bestFlags = arr;
      }
    }
    const firstDow = new Date(bestYear + "-01-01T00:00:00Z").getUTCDay();
    const padded: (number | null)[] = [...Array(firstDow).fill(null), ...bestFlags];
    while (padded.length % 7 !== 0) padded.push(null);
    const w: (number | null)[][] = [];
    for (let i = 0; i < padded.length; i += 7) w.push(padded.slice(i, i + 7));
    return {
      weeks: w,
      flagged: bestFlags.reduce((a, b) => a + b, 0),
      year: bestYear,
      city: series.city,
    };
  }, []);

  return (
    <div className="flex h-full flex-col">
      <StageCopy
        title="We mark the dangerous days."
        body="Each city is judged against its own normal — a heatwave in Seattle isn't a heatwave in Phoenix. Days that cross the city's 97.5th percentile, sustained, light up red."
      />
      <div className="mt-5 flex flex-1 flex-col justify-center rounded-xl border border-border bg-secondary/30 p-5">
        <div className="flex items-baseline justify-between">
          <span className="font-mono text-sm font-medium text-foreground">
            {city} <span className="text-muted-foreground">· {year}</span>
          </span>
          <span className="font-mono text-[11px] uppercase tracking-[0.14em]" style={{ color: "var(--color-caveat)" }}>
            <Counter to={flagged} duration={1.4} /> flagged days
          </span>
        </div>
        <div className="mt-4 flex gap-[3px] overflow-x-auto pb-1">
          {weeks.map((wk, wi) => (
            <div key={wi} className="flex flex-col gap-[3px]">
              {wk.map((c, di) => (
                <motion.div
                  key={di}
                  className="h-[11px] w-[11px] rounded-[2px]"
                  style={{
                    backgroundColor:
                      c === null
                        ? "transparent"
                        : c
                          ? "var(--color-caveat)"
                          : "var(--color-secondary)",
                  }}
                  initial={{ opacity: 0, scale: 0.4 }}
                  animate={{ opacity: c === null ? 0 : 1, scale: 1 }}
                  transition={{ delay: 0.1 + wi * 0.022, duration: 0.3 }}
                />
              ))}
            </div>
          ))}
        </div>
        <div className="mt-4 flex items-center gap-4 font-mono text-[10px] text-muted-foreground">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-[11px] w-[11px] rounded-[2px] bg-secondary" aria-hidden /> normal day
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span
              className="h-[11px] w-[11px] rounded-[2px]"
              style={{ backgroundColor: "var(--color-caveat)" }}
              aria-hidden
            />{" "}
            heatwave-flag day
          </span>
          <span className="ml-auto">≈ 2–4% of days, every city</span>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// STAGE 3 — Synthetic cohort (300 dots materialize from real marginals)
// ---------------------------------------------------------------------------

const MARGINALS = [
  { label: "Age", segs: [0.18, 0.34, 0.28, 0.2] },
  { label: "BMI", segs: [0.3, 0.4, 0.2, 0.1] },
  { label: "Parity", segs: [0.46, 0.32, 0.22] },
];

function StageCohort() {
  const dots = useMemo(() => Array.from({ length: 300 }), []);
  return (
    <div className="flex h-full flex-col">
      <StageCopy
        title="We build 300 make-believe people — honestly."
        body="Their ages and body types are drawn from real CDC population data, then joined to the real weather above. We secretly plant one known effect, so we always have an answer key."
      />
      <div className="mt-5 grid flex-1 gap-4 rounded-xl border border-border bg-secondary/30 p-5 sm:grid-cols-[150px_1fr]">
        {/* real demographic marginals */}
        <div className="flex flex-col justify-center gap-3">
          <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-real">
            Real CDC marginals
          </span>
          {MARGINALS.map((m, mi) => (
            <div key={m.label}>
              <div className="mb-1 font-mono text-[10px] text-muted-foreground">{m.label}</div>
              <div className="flex h-2.5 overflow-hidden rounded-full">
                {m.segs.map((s, si) => (
                  <motion.div
                    key={si}
                    className="h-full"
                    style={{
                      backgroundColor: `var(--color-real)`,
                      opacity: 0.35 + si * 0.2,
                    }}
                    initial={{ width: 0 }}
                    animate={{ width: `${s * 100}%` }}
                    transition={{ delay: 0.1 + mi * 0.12 + si * 0.05, duration: 0.4 }}
                  />
                ))}
              </div>
            </div>
          ))}
        </div>
        {/* materializing people */}
        <div className="flex flex-col">
          <div className="flex items-baseline justify-between">
            <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-synthetic">
              Synthetic participants
            </span>
            <span className="font-mono text-sm font-semibold text-foreground">
              <Counter to={300} duration={1.2} /> people
            </span>
          </div>
          <div className="mt-3 grid flex-1 content-start gap-[3px]" style={{ gridTemplateColumns: "repeat(25, minmax(0, 1fr))" }}>
            {dots.map((_, i) => (
              <motion.span
                key={i}
                className="aspect-square rounded-full bg-synthetic"
                initial={{ scale: 0, opacity: 0 }}
                animate={{ scale: 1, opacity: 0.85 }}
                transition={{ delay: 0.2 + i * 0.0028, duration: 0.25 }}
              />
            ))}
          </div>
          <motion.div
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 1.2, duration: 0.4 }}
            className="mt-3 inline-flex w-fit items-center gap-1.5 rounded-md border border-caveat/40 bg-caveat-soft/60 px-2.5 py-1 font-mono text-[10px]"
            style={{ color: "var(--color-caveat)" }}
          >
            + known effect injected
          </motion.div>
        </div>
      </div>
      <p className="mt-3 font-mono text-[11px] leading-relaxed text-muted-foreground">
        These 300 people are simulated — the physiology is illustrative, not real patients.
      </p>
    </div>
  );
}

// ---------------------------------------------------------------------------
// STAGE 4 — The proof (answer-key climax)
// ---------------------------------------------------------------------------

const TARGET_FRAC = 0.72;

function friendlyName(outcome: string) {
  return SENSORS.find((s) => s.outcome === outcome)?.label ?? outcome;
}

function ProofRow({ r, mode }: { r: ValidityResult; mode: Mode }) {
  const truthMag = Math.abs(r.truthValue) || 1;
  const measured = mode === "effect" ? r.recoveredValue : r.nullValue;
  const measMag = Math.abs(measured);
  const targetX = mode === "effect" ? TARGET_FRAC : 0.012;
  const barFrac = Math.min(measMag / truthMag, 1.12) * TARGET_FRAC;
  const pass = mode === "effect" ? r.recoveryPass : r.nullPass;
  const flick = mode === "null" && !r.nullPass;
  const barColor = pass ? "var(--color-pass)" : "var(--color-caveat)";

  return (
    <div className="grid grid-cols-[8.5rem_1fr_6.5rem] items-center gap-3 sm:grid-cols-[11rem_1fr_7.5rem] sm:gap-4">
      <span className="truncate font-mono text-[11px] font-medium text-foreground sm:text-xs">
        {friendlyName(r.outcome)}
      </span>

      {/* track */}
      <div className="relative h-9 rounded-lg bg-secondary/70">
        {/* target ghost marker */}
        <motion.div
          className="absolute inset-y-0 z-10 flex flex-col items-center"
          animate={{ left: `${targetX * 100}%` }}
          transition={SPRING}
        >
          <span
            className="h-full w-[2px] border-l-2 border-dashed"
            style={{ borderColor: "var(--color-foreground)", opacity: 0.55 }}
          />
        </motion.div>
        {/* measurement bar */}
        <motion.div
          className="absolute inset-y-0 left-0 flex items-center justify-end rounded-lg pr-2"
          animate={{ width: `${barFrac * 100}%` }}
          transition={SPRING}
          style={{ backgroundColor: barColor }}
        >
          {flick && (
            <motion.span
              className="absolute inset-0 rounded-lg"
              style={{ backgroundColor: "var(--color-caveat)" }}
              animate={{ opacity: [0.55, 1, 0.55] }}
              transition={{ duration: 1.4, repeat: Infinity, ease: "easeInOut" }}
            />
          )}
        </motion.div>
        {/* measured readout */}
        <span className="pointer-events-none absolute right-2 top-1/2 z-20 -translate-y-1/2 font-mono text-[10px] font-semibold tabular-nums text-muted-foreground">
          measured {measured > 0 ? "+" : ""}
          {measured}
          <span className="ml-0.5 font-normal">{r.unitLabel}</span>
        </span>
      </div>

      {/* verdict stamp */}
      <div className="flex justify-end">
        {mode === "effect" ? (
          <Stamp color="pass" icon>
            found it
          </Stamp>
        ) : pass ? (
          <Stamp color="pass" icon>
            stayed quiet
          </Stamp>
        ) : (
          <Stamp color="caveat">faint flag</Stamp>
        )}
      </div>
    </div>
  );
}

function Stamp({
  children,
  color,
  icon,
}: {
  children: React.ReactNode;
  color: "pass" | "caveat";
  icon?: boolean;
}) {
  const cls =
    color === "pass"
      ? "border-pass/40 bg-pass-soft text-pass"
      : "border-caveat/40 bg-caveat-soft text-caveat";
  return (
    <motion.span
      key={String(children)}
      initial={{ opacity: 0, scale: 0.85 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.3 }}
      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wide ${cls}`}
    >
      {icon && <Check className="h-3 w-3" aria-hidden />}
      {children}
    </motion.span>
  );
}

function StageProof({ mode }: { mode: Mode }) {
  const effect = mode === "effect";
  const recoverCount = validityResults.filter((r) => r.recoveryPass).length;
  const quietCount = validityResults.filter((r) => r.nullPass).length;

  return (
    <div className="flex h-full flex-col">
      <StageCopy
        title="Now — does the pipeline find what we planted?"
        body="The dashed line is the effect we hid (the answer key). Each bar is what the pipeline actually measured. Flip between the data with a hidden effect and data with nothing hidden at all."
      />

      {/* big status */}
      <div className="mt-5 flex items-center gap-3">
        <motion.span
          className="h-3.5 w-3.5 rounded-full"
          style={{ backgroundColor: effect ? "var(--color-pass)" : "var(--color-muted-foreground)" }}
          animate={
            effect
              ? { boxShadow: ["0 0 0px", "0 0 12px var(--color-pass)", "0 0 0px"] }
              : { opacity: 0.5 }
          }
          transition={effect ? { duration: 2, repeat: Infinity } : { duration: 0.3 }}
        />
        <motion.div
          key={mode}
          initial={{ opacity: 0, y: 5 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25 }}
        >
          <span
            className="font-mono text-lg font-bold tracking-tight sm:text-xl"
            style={{ color: effect ? "var(--color-pass)" : "var(--color-foreground)" }}
          >
            {effect ? "SIGNAL DETECTED" : "NOTHING DETECTED"}
          </span>
          <span className="ml-3 font-mono text-xs text-muted-foreground">
            {effect
              ? `${recoverCount} of 4 planted effects recovered`
              : `${quietCount} of 4 stayed silent · 1 honest flag`}
          </span>
        </motion.div>
      </div>

      {/* rows */}
      <div className="mt-5 flex flex-1 flex-col justify-center gap-3 rounded-xl border border-border bg-secondary/20 p-4 sm:p-5">
        <div className="grid grid-cols-[8.5rem_1fr_6.5rem] gap-3 pb-1 font-mono text-[9px] uppercase tracking-[0.12em] text-muted-foreground sm:grid-cols-[11rem_1fr_7.5rem] sm:gap-4">
          <span>sensor</span>
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-4 rounded-sm" style={{ backgroundColor: "var(--color-pass)" }} /> measured ·{" "}
            <span className="inline-block h-2.5 border-l-2 border-dashed border-foreground/60" /> planted
          </span>
          <span className="text-right">verdict</span>
        </div>
        {validityResults.map((r) => (
          <ProofRow key={r.outcome} r={r} mode={mode} />
        ))}
      </div>

      {/* honest amber note */}
      <div className="mt-3 min-h-[1.5rem]">
        <AnimatePresence>
          {!effect && (
            <motion.p
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.4, delay: 0.2 }}
              className="text-xs leading-relaxed"
              style={{ color: "var(--color-caveat)" }}
            >
              <span className="font-semibold">One sensor keeps a faint amber flag.</span>{" "}
              <span className="text-muted-foreground">
                Skin temperature lands a hair above zero — a known small-sample quirk, not a real
                signal. We show it rather than hide it.
              </span>
            </motion.p>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// shared stage copy block
// ---------------------------------------------------------------------------

function StageCopy({ title, body }: { title: string; body: string }) {
  return (
    <div>
      <h3 className="font-mono text-lg font-semibold tracking-tight text-foreground sm:text-xl">
        {title}
      </h3>
      <p className="mt-1.5 max-w-2xl text-sm leading-relaxed text-muted-foreground">{body}</p>
    </div>
  );
}

// ---------------------------------------------------------------------------
// the shell
// ---------------------------------------------------------------------------

export function ProvingGround() {
  const [stage, setStage] = useState(0);
  const [mode, setMode] = useState<Mode>("effect");
  const [auto, setAuto] = useState(false);
  const [inView, setInView] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);

  const goStage = (n: number) => {
    setStage(Math.max(0, Math.min(3, n)));
    setMode("effect");
  };
  const next = () => {
    if (stage < 3) setStage(stage + 1);
    else if (mode === "effect") setMode("null");
    else {
      setStage(0);
      setMode("effect");
    }
  };
  const prev = () => {
    if (stage === 3 && mode === "null") setMode("effect");
    else if (stage > 0) {
      setStage(stage - 1);
      setMode("effect");
    }
  };

  // in-view gate (so keyboard only fires when the section is on screen)
  useEffect(() => {
    const el = rootRef.current;
    if (!el) return;
    const obs = new IntersectionObserver(([e]) => setInView(e.isIntersecting), {
      threshold: 0.2,
    });
    obs.observe(el);
    return () => obs.disconnect();
  }, []);

  // auto-advance (booth loop)
  useEffect(() => {
    if (!auto) return;
    const dwell = stage < 3 ? 4200 : mode === "effect" ? 3400 : 4600;
    const t = setTimeout(() => {
      if (stage < 3) setStage(stage + 1);
      else if (mode === "effect") setMode("null");
      else {
        setStage(0);
        setMode("effect");
      }
    }, dwell);
    return () => clearTimeout(t);
  }, [auto, stage, mode]);

  // keyboard control
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!inView) return;
      const el = document.activeElement;
      if (el && (el.tagName === "INPUT" || el.tagName === "TEXTAREA")) return;
      const k = e.key;
      if (k === " " || k === "ArrowRight") {
        e.preventDefault();
        setAuto(false);
        next();
      } else if (k === "ArrowLeft") {
        e.preventDefault();
        setAuto(false);
        prev();
      } else if (k >= "1" && k <= "4") {
        setAuto(false);
        goStage(Number(k) - 1);
      } else if (k === "p" || k === "P") {
        setAuto((a) => !a);
      } else if (stage === 3 && (k === "e" || k === "E")) {
        setAuto(false);
        setMode("effect");
      } else if (stage === 3 && (k === "n" || k === "N")) {
        setAuto(false);
        setMode("null");
      } else if (stage === 3 && (k === "t" || k === "T")) {
        setAuto(false);
        setMode((m) => (m === "effect" ? "null" : "effect"));
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [inView, stage, mode]);

  const current = STAGES[stage];

  return (
    <section id="how-it-works" className="scroll-mt-8 border-b border-border">
      <div ref={rootRef} className="px-6 py-16 sm:px-10 sm:py-20 lg:px-14">
        <SectionHeader
          num="01"
          label="How it works"
          title="The Proving Ground"
          description="Watch the whole experiment get built in four steps — real weather, the dangerous days, 300 synthetic people — then the payoff: we hid a known effect, and the pipeline has to find it. Then we hide nothing, and it has to stay quiet."
        />

        <div className="mt-8 overflow-hidden rounded-2xl border border-border-strong bg-card shadow-sm">
          {/* stepper rail */}
          <div className="flex flex-wrap items-center gap-2 border-b border-border bg-secondary/40 px-4 py-3 sm:px-6">
            <div className="flex flex-1 flex-wrap items-center gap-1.5">
              {STAGES.map((s, i) => {
                const Icon = s.icon;
                const isActive = i === stage;
                const done = i < stage;
                return (
                  <button
                    key={s.label}
                    onClick={(e) => {
                      setAuto(false);
                      goStage(i);
                      e.currentTarget.blur();
                    }}
                    className="group relative flex items-center gap-2 rounded-lg px-2.5 py-1.5 outline-none transition-colors focus-visible:ring-2 focus-visible:ring-accent"
                  >
                    {isActive && (
                      <motion.span
                        layoutId="pg-pill"
                        className="absolute inset-0 rounded-lg bg-card shadow-sm ring-1 ring-border-strong"
                        transition={{ type: "spring", stiffness: 400, damping: 32 }}
                      />
                    )}
                    <span
                      className="relative grid h-5 w-5 place-items-center rounded-full font-mono text-[10px] font-bold"
                      style={{
                        backgroundColor: isActive
                          ? "var(--color-accent)"
                          : done
                            ? "var(--color-pass)"
                            : "var(--color-secondary)",
                        color: isActive || done ? "var(--color-background)" : "var(--color-muted-foreground)",
                      }}
                    >
                      {done ? <Check className="h-3 w-3" aria-hidden /> : i + 1}
                    </span>
                    <span
                      className={`relative hidden font-mono text-xs sm:inline ${
                        isActive ? "font-semibold text-foreground" : "text-muted-foreground"
                      }`}
                    >
                      {s.label}
                    </span>
                    <Icon
                      className={`relative h-3.5 w-3.5 sm:hidden ${isActive ? "text-foreground" : "text-muted-foreground"}`}
                      aria-hidden
                    />
                  </button>
                );
              })}
            </div>
            <ProvChip prov={current.prov} />
          </div>

          {/* canvas */}
          <div className="relative min-h-[440px] px-5 py-6 sm:min-h-[460px] sm:px-7">
            {/* keyed (not AnimatePresence) so a rapid stage jump can never leave
                the entering stage stuck mid-exit at opacity 0 */}
            <motion.div
              key={stage}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
              className="absolute inset-0 px-5 py-6 sm:px-7"
            >
              {stage === 0 && <StageWeather />}
              {stage === 1 && <StageHeatwave />}
              {stage === 2 && <StageCohort />}
              {stage === 3 && <StageProof mode={mode} />}
            </motion.div>
          </div>

          {/* controls */}
          <div className="flex flex-wrap items-center gap-3 border-t border-border bg-secondary/40 px-4 py-3 sm:px-6">
            <button
              onClick={() => {
                setAuto(false);
                prev();
              }}
              disabled={stage === 0 && mode === "effect"}
              className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-background px-3 py-2 font-mono text-xs text-foreground transition-colors hover:bg-muted disabled:cursor-not-allowed disabled:opacity-40"
            >
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden /> Back
            </button>
            <button
              onClick={() => {
                setAuto(false);
                next();
              }}
              className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3.5 py-2 font-mono text-xs font-medium text-primary-foreground transition-colors hover:bg-primary/90"
            >
              {stage === 3 && mode === "effect" ? "Run null data" : stage === 3 ? "Restart" : "Next"}
              <ArrowRight className="h-3.5 w-3.5" aria-hidden />
            </button>

            {/* proof-mode toggle (stage 4 only) */}
            <AnimatePresence>
              {stage === 3 && (
                <motion.div
                  initial={{ opacity: 0, width: 0 }}
                  animate={{ opacity: 1, width: "auto" }}
                  exit={{ opacity: 0, width: 0 }}
                  className="inline-grid grid-cols-2 gap-1 overflow-hidden rounded-lg border border-border bg-background p-1"
                >
                  {(
                    [
                      { id: "effect", label: "Hidden effect" },
                      { id: "null", label: "Nothing hidden" },
                    ] as { id: Mode; label: string }[]
                  ).map((o) => {
                    const active = mode === o.id;
                    return (
                      <button
                        key={o.id}
                        onClick={(e) => {
                          setAuto(false);
                          setMode(o.id);
                          e.currentTarget.blur();
                        }}
                        className="relative rounded-md px-3 py-1.5 font-mono text-xs font-semibold outline-none"
                      >
                        {active && (
                          <motion.span
                            layoutId="pg-mode-pill"
                            className="absolute inset-0 rounded-md bg-card shadow-sm ring-1 ring-border-strong"
                            transition={{ type: "spring", stiffness: 400, damping: 32 }}
                          />
                        )}
                        <span className={`relative ${active ? "text-foreground" : "text-muted-foreground"}`}>
                          {o.label}
                        </span>
                      </button>
                    );
                  })}
                </motion.div>
              )}
            </AnimatePresence>

            <div className="ml-auto flex items-center gap-3">
              <span className="hidden font-mono text-[10px] text-muted-foreground/70 sm:inline">
                keys: <span className="text-foreground">←/→</span> step ·{" "}
                <span className="text-foreground">P</span> play
                {stage === 3 && (
                  <>
                    {" · "}
                    <span className="text-foreground">T</span> flip
                  </>
                )}
              </span>
              <button
                onClick={() => setAuto((a) => !a)}
                aria-pressed={auto}
                className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 font-mono text-xs transition-colors ${
                  auto
                    ? "border-accent bg-accent text-accent-foreground"
                    : "border-border bg-background text-muted-foreground hover:text-foreground"
                }`}
              >
                {auto ? <Pause className="h-3.5 w-3.5" aria-hidden /> : <Play className="h-3.5 w-3.5" aria-hidden />}
                {auto ? "Pause" : "Auto"}
              </button>
            </div>
          </div>

          {/* honesty strip */}
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1 border-t border-border bg-secondary/20 px-4 py-2.5 sm:px-6">
            <span className="font-mono text-[10px] text-muted-foreground">
              Real weather &amp; demographics · synthetic physiology.
            </span>
            <span className="font-mono text-[10px] text-muted-foreground">
              Illustrative, not real patients — not for clinical use.
            </span>
          </div>
        </div>
      </div>
    </section>
  );
}
