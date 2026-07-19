import { useEffect, useState } from "react";
import { motion, useMotionValue, useTransform, animate } from "framer-motion";
import { GITHUB_URL, siteStats } from "@/data/benchmarkData";
import { Github, ExternalLink, ArrowDown } from "lucide-react";

type StatKind = "int" | "compact" | "range" | "fraction";

interface StatDef {
  label: string;
  kind: StatKind;
  numeric: number;
  display?: string;
  note: string;
}

const stats: StatDef[] = [
  {
    label: "Cities",
    kind: "int",
    numeric: siteStats.cityCount,
    note: "US, five climate families",
  },
  {
    label: "Real weather",
    kind: "range",
    numeric: 2025,
    display: siteStats.weatherYearRange,
    note: "ERA5 / ERA5-Land",
  },
  {
    label: "Participant-days",
    kind: "compact",
    numeric: siteStats.participantDays,
    note: "300 × 84-day windows",
  },
  {
    label: "Validity tests",
    kind: "fraction",
    numeric: 3,
    display: siteStats.validityTestsPassed,
    note: "recovery · null · HC subgroup",
  },
];

function CountUp({ stat }: { stat: StatDef }) {
  const mv = useMotionValue(0);
  const rounded = useTransform(mv, (v) => {
    if (stat.kind === "int") return Math.round(v).toString();
    if (stat.kind === "compact") return Math.round(v).toLocaleString();
    if (stat.kind === "range") {
      const startYear = 2020;
      const end = Math.round(startYear + (v / stat.numeric) * (2025 - startYear));
      return `${startYear}–${end}`;
    }
    // fraction e.g. "3 of 3"
    return `${Math.round(v)} of ${stat.numeric}`;
  });

  useEffect(() => {
    const controls = animate(mv, stat.numeric, {
      duration: 1.4,
      ease: [0.22, 1, 0.36, 1],
    });
    return controls.stop;
  }, [mv, stat.numeric]);

  return <motion.span>{rounded}</motion.span>;
}

export function Hero() {
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);

  return (
    <section id="top" className="scroll-mt-8 border-b border-border">
      <div className="px-6 py-16 sm:px-10 sm:py-20 lg:px-14">
        <div className="flex items-center gap-3 font-mono text-[11px] uppercase tracking-[0.18em] text-muted-foreground">
          <span className="h-px w-8 bg-border-strong" aria-hidden />
          <span>00 · Overview</span>
        </div>

        <h1 className="mt-6 font-mono text-4xl font-semibold leading-[1.05] tracking-tight text-foreground sm:text-5xl lg:text-6xl">
          HeatCycle
        </h1>
        <p className="mt-2 max-w-2xl font-mono text-sm text-accent sm:text-base">
          heat-strain × menstrual-cycle-phase benchmark
        </p>

        <p className="mt-8 max-w-3xl text-base leading-relaxed text-foreground sm:text-lg">
          An open benchmark testing whether physiological heat-strain response varies by menstrual
          cycle phase — real weather and real demographic marginals, joined to a synthetic cohort
          with a known hidden effect, plus the validation suite that proves a model can recover it
          and correctly find nothing when there's nothing there.
        </p>
        <p className="mt-4 max-w-3xl border-l-2 border-caveat/60 pl-4 text-sm italic text-muted-foreground">
          Synthetic physiology. Real weather and demographic marginals. Not for clinical or
          individual use.
        </p>

        <dl className="mt-12 grid grid-cols-2 divide-y divide-border border-y border-border sm:grid-cols-4 sm:divide-x sm:divide-y-0">
          {stats.map((s, i) => (
            <motion.div
              key={s.label}
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.08 * i, ease: "easeOut" }}
              className={`px-4 py-5 sm:px-5 ${i > 1 ? "" : "border-b border-border sm:border-b-0"}`}
            >
              <dt className="font-mono text-[10px] uppercase tracking-[0.16em] text-muted-foreground">
                {s.label}
              </dt>
              <dd className="mt-2 font-mono text-2xl font-semibold tabular-nums text-foreground sm:text-3xl">
                {mounted ? <CountUp stat={s} /> : s.display ?? "0"}
              </dd>
              <p className="mt-1 text-xs text-muted-foreground">{s.note}</p>
            </motion.div>
          ))}
        </dl>

        <div className="mt-10 flex flex-wrap gap-3">
          <a
            href="#how-it-works"
            className="inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2.5 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
          >
            Watch how it works
            <ArrowDown className="h-3.5 w-3.5" aria-hidden />
          </a>
          <a
            href={GITHUB_URL}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-2 rounded-md border border-border bg-background px-4 py-2.5 text-sm font-medium text-foreground transition-colors hover:bg-muted"
          >
            <Github className="h-3.5 w-3.5" aria-hidden />
            View on GitHub
            <ExternalLink className="h-3 w-3 text-muted-foreground" aria-hidden />
          </a>
        </div>
      </div>
    </section>
  );
}
