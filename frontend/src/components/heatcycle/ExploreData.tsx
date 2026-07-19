import { cohortSummary, heatwaveDailySeries } from "@/data/benchmarkData";
import { SectionHeader } from "./SectionHeader";
import { CalendarHeatmap } from "./CalendarHeatmap";
import { HeatwaveMap } from "./HeatwaveMap";

export function ExploreData() {
  const pct = Math.round(cohortSummary.hcUserFraction * 100);
  return (
    <section id="explore" className="scroll-mt-8 border-b border-border bg-paper">
      <div className="px-6 py-16 sm:px-10 sm:py-20 lg:px-14">
        <SectionHeader num="02" label="Coverage" title="Explore the data" />

        <div className="mt-10 grid gap-6 xl:grid-cols-5">
          <div className="rounded-lg border border-border bg-card xl:col-span-3">
            <div className="grid grid-cols-[minmax(0,1fr)_auto] items-baseline gap-3 border-b border-border px-5 py-4">
              <h3 className="min-w-0 truncate font-mono text-sm font-medium text-foreground">
                Fig. 2 — City coverage · heatwave days 2020–2025
              </h3>
              <span className="shrink-0 font-mono text-[10px] uppercase tracking-[0.16em] text-real">
                Real · ERA5
              </span>
            </div>
            <div className="px-5 py-5">
              <HeatwaveMap />
              <p className="mt-4 max-w-3xl text-[12px] leading-relaxed text-muted-foreground">
                Circle size and color show each city's count of absolute-threshold
                heatwave days, 2020–2025 (Open-Meteo ERA5) — a descriptive view;
                the benchmark's statistical model uses a per-city percentile heat
                definition instead, since absolute thresholds aren't comparable
                across climates.
              </p>
            </div>
          </div>


          <div className="rounded-lg border border-border bg-card xl:col-span-2">
            <div className="grid grid-cols-[minmax(0,1fr)_auto] items-baseline gap-3 border-b border-border px-5 py-4">
              <h3 className="min-w-0 truncate font-mono text-sm font-medium text-foreground">
                Cohort composition
              </h3>
              <span className="shrink-0 font-mono text-[10px] uppercase tracking-[0.16em] text-synthetic">
                Synthetic
              </span>
            </div>
            <dl className="divide-y divide-border px-5 py-2">
              <Row label="Participants / cohort" value={cohortSummary.participantsPerCohort.toString()} />
              <Row
                label="Window length"
                value={`${cohortSummary.windowDays} days`}
                sub={cohortSummary.cyclesRepresented}
              />
              <Row
                label="HC-user fraction"
                value={`${pct}%`}
                sub={`${Math.round(cohortSummary.hcUserFraction * cohortSummary.participantsPerCohort)} of ${cohortSummary.participantsPerCohort}`}
              />
              <Row label="Cycle phases" value={cohortSummary.phases.join(" · ")} mono />
              <Row label="Age range" value={cohortSummary.ageRange} />
            </dl>
          </div>
        </div>

        <div className="mt-10">
          <div className="mb-4 flex items-baseline justify-between">
            <h3 className="font-mono text-sm font-medium text-foreground">
              Fig. 3 — Absolute heatwave-flag days, 2020–2025
            </h3>
            <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
              one cell = one day · May–Sep weather, off-season = 0
            </span>
          </div>
          <div className="grid gap-4 lg:grid-cols-2">
            {heatwaveDailySeries.map((s) => (
              <CalendarHeatmap key={s.city} series={s} />
            ))}
          </div>
          <p className="mt-4 max-w-3xl text-[12px] leading-relaxed text-muted-foreground">
            Flags come from <code className="font-mono text-[11px]">data/raw/weather_daily_flagged.csv</code>{" "}
            (<code className="font-mono text-[11px]">heatwave_flag_absolute</code>). Counts match Fig. 2.
          </p>
        </div>
      </div>
    </section>
  );
}

function Row({
  label,
  value,
  sub,
  mono,
}: {
  label: string;
  value: string;
  sub?: string;
  mono?: boolean;
}) {
  return (
    <div className="grid grid-cols-[minmax(0,1fr)_auto] items-baseline gap-4 py-3 text-sm">
      <dt className="min-w-0 truncate text-muted-foreground">{label}</dt>
      <dd className="text-right">
        <div
          className={`font-medium text-foreground ${mono ? "font-mono text-xs" : "font-mono text-sm"}`}
        >
          {value}
        </div>
        {sub && <div className="mt-0.5 text-[11px] text-muted-foreground">{sub}</div>}
      </dd>
    </div>
  );
}
