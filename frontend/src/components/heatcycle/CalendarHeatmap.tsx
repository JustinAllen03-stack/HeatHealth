import { useMemo } from "react";
import type { DailyHeatwaveSeries } from "@/data/benchmarkData";

interface Props {
  series: DailyHeatwaveSeries;
}

// Compact GitHub-style calendar heatmap.
// Layout: one column per ISO week, 7 rows (Sun→Sat), years stacked vertically.
export function CalendarHeatmap({ series }: Props) {
  const years = useMemo(() => groupByYear(series), [series]);
  const totalFlagged = series.flags.reduce((a, b) => a + b, 0);

  return (
    <div className="rounded-lg border border-border bg-card">
      <div className="grid grid-cols-[minmax(0,1fr)_auto] items-baseline gap-3 border-b border-border px-5 py-4">
        <h4 className="min-w-0 truncate font-mono text-sm font-medium text-foreground">
          {series.city}
          <span className="text-muted-foreground">, {series.state}</span>
        </h4>
        <span className="shrink-0 font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
          {totalFlagged.toLocaleString()} flagged days
        </span>
      </div>
      <div className="space-y-3 px-4 py-4">
        {years.map((y) => (
          <YearRow key={y.year} year={y.year} cells={y.cells} />
        ))}
        <Legend />
      </div>
    </div>
  );
}

interface YearData {
  year: number;
  cells: { flag: number; date: string }[];
}

function groupByYear(series: DailyHeatwaveSeries): YearData[] {
  const start = new Date(series.startDate + "T00:00:00Z");
  const map = new Map<number, YearData>();
  series.flags.forEach((flag, i) => {
    const d = new Date(start.getTime() + i * 86400000);
    const y = d.getUTCFullYear();
    if (!map.has(y)) map.set(y, { year: y, cells: [] });
    map.get(y)!.cells.push({
      flag,
      date: d.toISOString().slice(0, 10),
    });
  });
  return Array.from(map.values()).sort((a, b) => a.year - b.year);
}

function YearRow({ year, cells }: YearData) {
  // Build week columns: pad leading days so week starts on Sunday.
  const firstDow = new Date(cells[0].date + "T00:00:00Z").getUTCDay();
  const padded: (typeof cells[number] | null)[] = [
    ...Array(firstDow).fill(null),
    ...cells,
  ];
  while (padded.length % 7 !== 0) padded.push(null);
  const weeks: (typeof padded[number])[][] = [];
  for (let i = 0; i < padded.length; i += 7) weeks.push(padded.slice(i, i + 7));

  return (
    <div>
      <div className="mb-1 font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
        {year}
      </div>
      <div className="overflow-x-auto">
        <div className="flex gap-[2px]">
          {weeks.map((wk, wi) => (
            <div key={wi} className="flex flex-col gap-[2px]">
              {wk.map((c, di) => (
                <div
                  key={di}
                  className={`h-[9px] w-[9px] rounded-[2px] ${
                    c === null
                      ? "bg-transparent"
                      : c.flag
                        ? "bg-caveat"
                        : "bg-secondary"
                  }`}
                  title={c ? `${c.date} · ${c.flag ? "heatwave flag" : "no flag"}` : ""}
                  aria-hidden
                />
              ))}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function Legend() {
  return (
    <div className="flex items-center gap-3 border-t border-border pt-3 font-mono text-[10px] text-muted-foreground">
      <span>Legend</span>
      <span className="inline-flex items-center gap-1.5">
        <span className="h-[9px] w-[9px] rounded-[2px] bg-secondary" aria-hidden />
        no flag
      </span>
      <span className="inline-flex items-center gap-1.5">
        <span className="h-[9px] w-[9px] rounded-[2px] bg-caveat" aria-hidden />
        heatwave-flag day
      </span>
    </div>
  );
}
