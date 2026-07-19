import { motion } from "framer-motion";
import { modelCoefficients, modelSummary, type ModelCoefficient } from "@/data/benchmarkData";
import { SectionHeader } from "./SectionHeader";
import { ChevronDown } from "lucide-react";

const OUTCOMES = [
  "resting_HR_bpm",
  "RMSSD_ms",
  "sleep_efficiency_pct",
  "wrist_skin_temp_dev_C",
] as const;

// ---------------------------------------------------------------------------
// "For the scientists" — the raw mixed-effects estimator behind the detector.
// Demoted below the accessible Headroom Detector (section 01) and collapsed by
// default. Static forest cards (no competing toggle); the one interactive trust
// moment lives in the detector.
// ---------------------------------------------------------------------------

const TEST_META: Record<
  ModelCoefficient["test"],
  { label: string; colorVar: string; swatchClass: string }
> = {
  recovery: { label: "recovery (non-HC)", colorVar: "var(--color-real)", swatchClass: "bg-real" },
  null: { label: "null cohort", colorVar: "var(--color-accent)", swatchClass: "bg-accent" },
  hc: { label: "HC subgroup", colorVar: "var(--color-pass)", swatchClass: "bg-pass" },
};

const TEST_ORDER: ModelCoefficient["test"][] = ["recovery", "null", "hc"];

function niceDomain(rows: ModelCoefficient[]): [number, number] {
  const lo = Math.min(0, ...rows.map((r) => r.ciLow));
  const hi = Math.max(0, ...rows.map((r) => r.ciHigh));
  const pad = (hi - lo) * 0.12 || 0.1;
  return [lo - pad, hi + pad];
}

function niceTicks([lo, hi]: [number, number]): number[] {
  const span = hi - lo;
  const raw = span / 4;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const steps = [1, 2, 2.5, 5, 10];
  const step = steps.map((s) => s * mag).find((s) => s >= raw) ?? 10 * mag;
  const start = Math.ceil(lo / step) * step;
  const ticks: number[] = [];
  for (let v = start; v <= hi + 1e-9; v += step) ticks.push(Number(v.toFixed(6)));
  return ticks;
}

function fmt(v: number): string {
  const a = Math.abs(v);
  if (a >= 100) return v.toFixed(0);
  if (a >= 10) return v.toFixed(1);
  if (a >= 1) return v.toFixed(2);
  return v.toFixed(3);
}

function ForestCard({ outcome, index }: { outcome: string; index: number }) {
  const rows = TEST_ORDER.map(
    (t) => modelCoefficients.find((c) => c.outcome === outcome && c.test === t)!,
  );
  const domain = niceDomain(rows);
  const ticks = niceTicks(domain);
  const width = 100; // percent, using SVG viewBox
  const scale = (v: number) => ((v - domain[0]) / (domain[1] - domain[0])) * width;

  return (
    <motion.article
      initial={{ opacity: 0, y: 16 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-80px" }}
      transition={{ duration: 0.45, delay: index * 0.08, ease: "easeOut" }}
      className="rounded-lg border border-border bg-card"
    >
      <div className="flex items-baseline justify-between gap-3 border-b border-border bg-secondary/60 px-5 py-3">
        <code className="min-w-0 truncate font-mono text-sm font-medium text-foreground">
          {outcome}
        </code>
        <span className="shrink-0 font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
          β · 95% CI
        </span>
      </div>
      <div className="px-5 py-5">
        <svg viewBox={`0 0 ${width} 90`} preserveAspectRatio="none" className="block h-40 w-full">
          {ticks.map((t) => (
            <line
              key={t}
              x1={scale(t)}
              x2={scale(t)}
              y1={0}
              y2={72}
              stroke="var(--color-border)"
              strokeWidth={0.15}
              strokeDasharray={t === 0 ? undefined : "0.6 0.8"}
            />
          ))}
          {domain[0] <= 0 && domain[1] >= 0 && (
            <line
              x1={scale(0)}
              x2={scale(0)}
              y1={0}
              y2={72}
              stroke="var(--color-foreground)"
              strokeWidth={0.25}
              strokeDasharray="1 1"
            />
          )}
          {rows.map((r, i) => {
            const y = 12 + i * 24;
            const x1 = scale(r.ciLow);
            const x2 = scale(r.ciHigh);
            const xc = scale(r.coef);
            const color = TEST_META[r.test].colorVar;
            return (
              <g key={r.test}>
                <line
                  x1={x1}
                  x2={x2}
                  y1={y}
                  y2={y}
                  stroke={color}
                  strokeWidth={1.1}
                  strokeLinecap="round"
                  vectorEffect="non-scaling-stroke"
                />
                <line
                  x1={x1}
                  x2={x1}
                  y1={y - 2}
                  y2={y + 2}
                  stroke={color}
                  strokeWidth={0.6}
                  vectorEffect="non-scaling-stroke"
                />
                <line
                  x1={x2}
                  x2={x2}
                  y1={y - 2}
                  y2={y + 2}
                  stroke={color}
                  strokeWidth={0.6}
                  vectorEffect="non-scaling-stroke"
                />
                <circle cx={xc} cy={y} r={1.6} fill={color} />
              </g>
            );
          })}
          {ticks.map((t) => (
            <text
              key={`lbl-${t}`}
              x={scale(t)}
              y={86}
              textAnchor="middle"
              fontFamily="JetBrains Mono, monospace"
              fontSize={4}
              fill="var(--color-muted-foreground)"
            >
              {fmt(t)}
            </text>
          ))}
        </svg>

        <ul className="mt-4 space-y-1.5">
          {rows.map((r) => (
            <li
              key={r.test}
              className="grid grid-cols-[auto_1fr_auto] items-baseline gap-3 font-mono text-[11px]"
            >
              <span className="inline-flex items-center gap-1.5 text-muted-foreground">
                <span
                  className={`h-2 w-2 rounded-full ${TEST_META[r.test].swatchClass}`}
                  aria-hidden
                />
                {TEST_META[r.test].label}
              </span>
              <span className="text-muted-foreground">
                [{fmt(r.ciLow)}, {fmt(r.ciHigh)}]
              </span>
              <span className="font-medium text-foreground">β = {fmt(r.coef)}</span>
            </li>
          ))}
        </ul>
      </div>
    </motion.article>
  );
}

export function ModelSection() {
  return (
    <section id="model" className="scroll-mt-8 border-b border-border bg-background">
      <div className="px-6 py-16 sm:px-10 sm:py-20 lg:px-14">
        <SectionHeader
          num="03"
          label="For the scientists"
          title="The raw estimator"
          description="The proof above is backed by a standard mixed-effects model — one formula applied identically to four outcomes and two cohorts. Every coefficient, in native units, with 95% intervals."
        />

        <details className="group mt-8 rounded-lg border border-border bg-card">
          <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-5 py-4 font-mono text-sm text-foreground marker:hidden">
            <span>
              Show the raw estimator — coefficients, native units, 95% intervals
            </span>
            <ChevronDown
              className="h-4 w-4 shrink-0 text-muted-foreground transition-transform group-open:rotate-180"
              aria-hidden
            />
          </summary>

          <div className="border-t border-border px-5 py-6">
            <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_auto] lg:items-start">
              <div className="rounded-lg border border-border bg-secondary/30">
                <div className="border-b border-border px-5 py-3">
                  <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
                    Formula
                  </span>
                </div>
                <div className="px-5 py-5">
                  <code className="block overflow-x-auto whitespace-nowrap font-mono text-sm text-foreground sm:text-base">
                    {modelSummary.formula}
                  </code>
                  <div className="mt-5 grid grid-cols-2 gap-6 border-t border-border pt-4 sm:max-w-md">
                    <div>
                      <div className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
                        observations
                      </div>
                      <div className="mt-1 font-mono text-lg font-semibold text-foreground">
                        {modelSummary.nObservations.toLocaleString()}
                      </div>
                    </div>
                    <div>
                      <div className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
                        participants
                      </div>
                      <div className="mt-1 font-mono text-lg font-semibold text-foreground">
                        {modelSummary.nParticipants}
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <div className="rounded-lg border border-border bg-secondary/30 px-5 py-4 lg:min-w-[220px]">
                <div className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
                  Three tests per outcome
                </div>
                <ul className="mt-3 space-y-2 font-mono text-[11px]">
                  {TEST_ORDER.map((t) => (
                    <li key={t} className="inline-flex w-full items-center gap-2 text-foreground">
                      <span
                        className={`h-2.5 w-2.5 rounded-full ${TEST_META[t].swatchClass}`}
                        aria-hidden
                      />
                      {TEST_META[t].label}
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="mt-8 grid gap-5 md:grid-cols-2">
              {OUTCOMES.map((o, i) => (
                <ForestCard key={o} outcome={o} index={i} />
              ))}
            </div>

            <div
              className="mt-8 rounded-lg border-2 border-dashed p-6"
              style={{ borderColor: "var(--color-muted-foreground)", opacity: 0.75 }}
            >
              <div className="flex flex-wrap items-center gap-3">
                <h3
                  className="font-mono text-sm font-medium"
                  style={{ color: "var(--color-muted-foreground)" }}
                >
                  Predictive classifier
                </h3>
                <span
                  className="rounded-sm border px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-[0.14em]"
                  style={{
                    borderColor: "var(--color-muted-foreground)",
                    color: "var(--color-muted-foreground)",
                  }}
                >
                  coming soon
                </span>
              </div>
              <p
                className="mt-3 max-w-2xl text-sm leading-relaxed"
                style={{ color: "var(--color-muted-foreground)" }}
              >
                Not yet trained. This is a planned extension, not a live feature.
              </p>
            </div>
          </div>
        </details>
      </div>
    </section>
  );
}
