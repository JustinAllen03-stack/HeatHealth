import { useEffect, useMemo, useRef, useState } from "react";
import { geoAlbersUsa, geoPath } from "d3-geo";
import { scaleSqrt, scaleSequential } from "d3-scale";
import { feature, mesh } from "topojson-client";
import type { FeatureCollection } from "geojson";
import type { Topology, GeometryCollection } from "topojson-specification";
import { motion, AnimatePresence } from "framer-motion";
import { BarChart, Bar, XAxis, YAxis, ResponsiveContainer, Cell } from "recharts";
import { cities, cityHeatwaveData, type CityHeatwave } from "@/data/benchmarkData";

const WIDTH = 960;
const HEIGHT = 560;
const TOPO_URL = "https://cdn.jsdelivr.net/npm/us-atlas@3/states-10m.json";

type Mode = "absolute" | "percentile";

function hue(t: number): string {
  const l = 88 - t * 55;
  const c = 0.05 + t * 0.11;
  return `oklch(${l}% ${c.toFixed(3)} 248)`;
}

interface Hover {
  x: number;
  y: number;
  name: string;
  days: number;
  label: string;
}

const climateByCity: Record<string, string> = Object.fromEntries(
  cities.map((c) => [c.name, `${c.climateType} · ${c.state}`]),
);

export function HeatwaveMap() {
  const [topo, setTopo] = useState<Topology | null>(null);
  const [hover, setHover] = useState<Hover | null>(null);
  const [mode, setMode] = useState<Mode>("absolute");
  const [selected, setSelected] = useState<CityHeatwave | null>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetch(TOPO_URL)
      .then((r) => r.json())
      .then((data: Topology) => {
        if (!cancelled) setTopo(data);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, []);

  const projection = useMemo(
    () => geoAlbersUsa().scale(1200).translate([WIDTH / 2, HEIGHT / 2]),
    [],
  );
  const path = useMemo(() => geoPath(projection), [projection]);

  const domain = mode === "absolute" ? [0, 450] : [0, 25];
  const rScale = useMemo(
    () => scaleSqrt().domain(domain).range([3, 26]),
    [mode],
  );
  const cScale = useMemo(
    () => scaleSequential<string>((t) => hue(t)).domain(domain),
    [mode],
  );

  const states = useMemo(() => {
    if (!topo) return null;
    const obj = topo.objects.states as GeometryCollection;
    return feature(topo, obj) as unknown as FeatureCollection;
  }, [topo]);

  const borders = useMemo(() => {
    if (!topo) return null;
    const obj = topo.objects.states as GeometryCollection;
    return mesh(topo, obj, (a, b) => a !== b);
  }, [topo]);

  const points = useMemo(() => {
    return cityHeatwaveData
      .map((c) => {
        const p = projection([c.lon, c.lat]);
        if (!p) return null;
        return { city: c, x: p[0], y: p[1] };
      })
      .filter((p): p is { city: CityHeatwave; x: number; y: number } => p !== null)
      .sort(
        (a, b) =>
          b.city[mode === "absolute" ? "absoluteHeatwaveDays" : "percentileHeatwaveDays"] -
          a.city[mode === "absolute" ? "absoluteHeatwaveDays" : "percentileHeatwaveDays"],
      );
  }, [projection, mode]);

  const legendTicks = mode === "absolute" ? [10, 100, 300, 450] : [5, 12, 20, 25];
  const legendMax = mode === "absolute" ? 450 : 25;

  return (
    <div className="relative">
      {/* Mode toggle */}
      <div className="mb-4 flex items-center gap-3">
        <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
          heat definition
        </span>
        <div className="inline-flex rounded-[12px] border border-border p-0.5">
          {(["absolute", "percentile"] as Mode[]).map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setMode(m)}
              className={`relative rounded-[10px] px-3 py-1 font-mono text-[11px] uppercase tracking-[0.12em] transition-colors ${
                mode === m
                  ? "text-background"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              {mode === m && (
                <motion.span
                  layoutId="heatmode-pill"
                  className="absolute inset-0 rounded-[10px] bg-foreground"
                  transition={{ type: "spring", stiffness: 400, damping: 32 }}
                />
              )}
              <span className="relative">{m}</span>
            </button>
          ))}
        </div>
      </div>

      <svg
        ref={svgRef}
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        className="block h-auto w-full"
        role="img"
        aria-label="US map of heatwave days by city, 2020–2025"
        onMouseLeave={() => setHover(null)}
      >
        {states && (
          <g>
            {states.features.map((f, i) => (
              <path
                key={i}
                d={path(f) ?? undefined}
                fill="var(--color-secondary)"
                stroke="none"
              />
            ))}
          </g>
        )}
        {borders && (
          <path
            d={path(borders) ?? undefined}
            fill="none"
            stroke="var(--color-border)"
            strokeWidth={0.75}
            strokeLinejoin="round"
          />
        )}
        <g>
          {points.map((p) => {
            const value =
              mode === "absolute"
                ? p.city.absoluteHeatwaveDays
                : p.city.percentileHeatwaveDays;
            const r = rScale(value);
            const fill = cScale(value);
            const isSelected = selected?.name === p.city.name;
            return (
              <motion.circle
                key={p.city.name}
                cx={p.x}
                cy={p.y}
                initial={false}
                animate={{ r, fill }}
                transition={{ duration: 0.4, ease: "easeOut" }}
                fillOpacity={0.85}
                stroke={
                  isSelected ? "var(--color-foreground)" : "var(--color-foreground)"
                }
                strokeOpacity={isSelected ? 1 : 0.35}
                strokeWidth={isSelected ? 2 : 0.75}
                onMouseEnter={() =>
                  setHover({
                    x: p.x,
                    y: p.y - r - 6,
                    name: p.city.name,
                    days: value,
                    label: mode === "absolute" ? "days" : "days (pct)",
                  })
                }
                onClick={() => setSelected(p.city)}
                className="cursor-pointer"
              />
            );
          })}
        </g>
        {hover && (
          <g pointerEvents="none" transform={`translate(${hover.x}, ${hover.y})`}>
            <rect
              x={-70}
              y={-34}
              width={140}
              height={34}
              rx={4}
              fill="var(--color-foreground)"
            />
            <text
              x={0}
              y={-20}
              textAnchor="middle"
              className="fill-background"
              style={{ font: "500 12px var(--font-sans)" }}
            >
              {hover.name}
            </text>
            <text
              x={0}
              y={-6}
              textAnchor="middle"
              className="fill-background/80"
              style={{ font: "500 11px var(--font-mono)" }}
            >
              {hover.days.toLocaleString()} {hover.label}
            </text>
          </g>
        )}
      </svg>

      {/* Legend */}
      <div className="mt-4 flex flex-wrap items-center gap-x-6 gap-y-3">
        <div className="flex items-center gap-2">
          <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
            days
          </span>
          <span className="font-mono text-[11px] text-muted-foreground">0</span>
          <div
            className="h-2 w-40 rounded-sm"
            style={{
              background: `linear-gradient(to right, ${hue(0)}, ${hue(0.25)}, ${hue(0.5)}, ${hue(0.75)}, ${hue(1)})`,
            }}
            aria-hidden
          />
          <span className="font-mono text-[11px] text-muted-foreground">
            {legendMax}
          </span>
        </div>
        <div className="flex items-center gap-3">
          {legendTicks.map((v) => (
            <div key={v} className="flex items-center gap-1.5">
              <svg width={rScale(v) * 2 + 2} height={rScale(v) * 2 + 2}>
                <circle
                  cx={rScale(v) + 1}
                  cy={rScale(v) + 1}
                  r={rScale(v)}
                  fill="var(--color-muted-foreground)"
                  fillOpacity={0.35}
                  stroke="var(--color-muted-foreground)"
                  strokeWidth={0.5}
                />
              </svg>
              <span className="font-mono text-[11px] text-muted-foreground">{v}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Detail panel */}
      <AnimatePresence mode="wait">
        {selected && (
          <motion.div
            key={selected.name}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 8 }}
            transition={{ duration: 0.25 }}
            className="mt-6 rounded-[12px] border border-border bg-card p-5"
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
                  city detail
                </div>
                <h4 className="mt-1 font-mono text-lg text-foreground">
                  {selected.name}
                </h4>
                <div className="mt-0.5 text-sm text-muted-foreground">
                  {climateByCity[selected.name] ?? "—"}
                </div>
              </div>
              <button
                type="button"
                onClick={() => setSelected(null)}
                className="font-mono text-[11px] uppercase tracking-[0.12em] text-muted-foreground hover:text-foreground"
              >
                close
              </button>
            </div>

            <div className="mt-5 grid gap-6 md:grid-cols-[220px_1fr]">
              <div className="space-y-3">
                <div>
                  <div className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
                    absolute threshold
                  </div>
                  <div className="font-mono text-2xl text-foreground">
                    {selected.absoluteHeatwaveDays}
                    <span className="ml-1 text-sm text-muted-foreground">days</span>
                  </div>
                </div>
                <div>
                  <div className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
                    per-city percentile
                  </div>
                  <div className="font-mono text-2xl text-foreground">
                    {selected.percentileHeatwaveDays}
                    <span className="ml-1 text-sm text-muted-foreground">days</span>
                  </div>
                </div>
              </div>

              <div>
                <div className="mb-2 font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
                  yearly heatwave days (absolute)
                </div>
                <div className="h-40 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={selected.yearlyHeatwaveDays.map((v, i) => ({
                        year: String(2020 + i),
                        days: v,
                      }))}
                      margin={{ top: 8, right: 8, bottom: 4, left: -16 }}
                    >
                      <XAxis
                        dataKey="year"
                        stroke="var(--color-muted-foreground)"
                        tick={{ fontSize: 11, fontFamily: "var(--font-mono)" }}
                        tickLine={false}
                        axisLine={{ stroke: "var(--color-border)" }}
                      />
                      <YAxis
                        stroke="var(--color-muted-foreground)"
                        tick={{ fontSize: 11, fontFamily: "var(--font-mono)" }}
                        tickLine={false}
                        axisLine={{ stroke: "var(--color-border)" }}
                        width={40}
                      />
                      <Bar dataKey="days" radius={[2, 2, 0, 0]}>
                        {selected.yearlyHeatwaveDays.map((v, i) => (
                          <Cell key={i} fill={hue(Math.min(1, v / 100))} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
