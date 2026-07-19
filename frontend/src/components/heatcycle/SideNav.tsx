import { useEffect, useState } from "react";
import { Thermometer, Github, ExternalLink, Menu, X } from "lucide-react";
import { GITHUB_URL } from "@/data/benchmarkData";

const SECTIONS = [
  { id: "top", num: "00", label: "Overview" },
  { id: "how-it-works", num: "01", label: "How it works" },
  { id: "explore", num: "02", label: "Explore the data" },
  { id: "model", num: "03", label: "The details" },
  { id: "sensors", num: "04", label: "The four sensors" },
  { id: "limitations", num: "05", label: "Limitations" },
  { id: "get-the-data", num: "06", label: "Get the data" },
];

function useActiveSection() {
  const [active, setActive] = useState("top");
  useEffect(() => {
    const els = SECTIONS.map((s) => document.getElementById(s.id)).filter(
      (el): el is HTMLElement => !!el,
    );
    if (!els.length) return;
    const obs = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((e) => e.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio);
        if (visible[0]) setActive(visible[0].target.id);
      },
      { rootMargin: "-30% 0px -55% 0px", threshold: [0, 0.25, 0.5, 0.75, 1] },
    );
    els.forEach((el) => obs.observe(el));
    return () => obs.disconnect();
  }, []);
  return active;
}

export function SideNav() {
  const active = useActiveSection();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <>
      {/* Mobile top bar */}
      <header className="sticky top-0 z-40 flex items-center justify-between border-b border-border bg-background/95 px-4 py-3 backdrop-blur md:hidden">
        <a href="#top" className="inline-flex items-center gap-2 font-mono text-sm font-semibold">
          <Thermometer className="h-4 w-4 text-accent" aria-hidden />
          HeatCycle
        </a>
        <button
          type="button"
          onClick={() => setMobileOpen((v) => !v)}
          className="inline-flex h-9 w-9 items-center justify-center rounded-md border border-border text-foreground"
          aria-label="Toggle navigation"
        >
          {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
        </button>
      </header>
      {mobileOpen && (
        <nav className="sticky top-[57px] z-30 border-b border-border bg-background md:hidden">
          <ol className="divide-y divide-border">
            {SECTIONS.map((s) => (
              <li key={s.id}>
                <a
                  href={`#${s.id}`}
                  onClick={() => setMobileOpen(false)}
                  className="flex items-baseline gap-3 px-4 py-3 text-sm"
                >
                  <span className="font-mono text-xs text-muted-foreground">{s.num}</span>
                  <span
                    className={
                      active === s.id ? "font-medium text-foreground" : "text-muted-foreground"
                    }
                  >
                    {s.label}
                  </span>
                </a>
              </li>
            ))}
            <li>
              <a
                href={GITHUB_URL}
                target="_blank"
                rel="noreferrer"
                className="flex items-center gap-2 px-4 py-3 text-sm text-foreground"
              >
                <Github className="h-3.5 w-3.5" /> GitHub
                <ExternalLink className="h-3 w-3 text-muted-foreground" />
              </a>
            </li>
          </ol>
        </nav>
      )}

      {/* Desktop fixed sidebar */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 flex-col border-r border-border bg-paper md:flex">
        <div className="border-b border-border px-6 py-6">
          <a href="#top" className="inline-flex items-center gap-2">
            <span className="grid h-8 w-8 place-items-center rounded-md border border-border-strong bg-primary text-primary-foreground">
              <Thermometer className="h-4 w-4" aria-hidden />
            </span>
            <span className="font-mono text-base font-semibold tracking-tight text-foreground">
              HeatCycle
            </span>
          </a>
          <p className="mt-3 text-[11px] uppercase tracking-[0.14em] text-muted-foreground">
            Benchmark v0.1 · Preprint
          </p>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-6">
          <p className="px-3 pb-2 font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
            Contents
          </p>
          <ol className="space-y-0.5">
            {SECTIONS.map((s) => {
              const isActive = active === s.id;
              return (
                <li key={s.id}>
                  <a
                    href={`#${s.id}`}
                    className={`group relative flex items-baseline gap-3 rounded-md px-3 py-2 text-sm transition-colors ${
                      isActive
                        ? "bg-secondary text-foreground"
                        : "text-muted-foreground hover:bg-secondary/60 hover:text-foreground"
                    }`}
                  >
                    <span
                      className={`absolute left-0 top-1.5 h-5 w-0.5 rounded-r transition-colors ${
                        isActive ? "bg-accent" : "bg-transparent"
                      }`}
                      aria-hidden
                    />
                    <span className="font-mono text-[11px] text-muted-foreground">{s.num}</span>
                    <span className={isActive ? "font-medium" : ""}>{s.label}</span>
                  </a>
                </li>
              );
            })}
          </ol>
        </nav>

        <div className="border-t border-border px-6 py-5 text-[11px] text-muted-foreground">
          <p className="leading-relaxed">
            Synthetic physiology. Not for clinical or individual use.
          </p>
          <a
            href={GITHUB_URL}
            target="_blank"
            rel="noreferrer"
            className="mt-4 inline-flex items-center gap-1.5 rounded-md border border-border bg-background px-2.5 py-1.5 text-xs font-medium text-foreground transition-colors hover:bg-muted"
          >
            <Github className="h-3.5 w-3.5" />
            View on GitHub
            <ExternalLink className="h-3 w-3 text-muted-foreground" />
          </a>
        </div>
      </aside>
    </>
  );
}
