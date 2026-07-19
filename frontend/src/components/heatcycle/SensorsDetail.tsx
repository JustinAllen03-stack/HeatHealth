import { motion } from "framer-motion";
import { validityResults } from "@/data/benchmarkData";
import { SectionHeader } from "./SectionHeader";
import { Check, AlertTriangle } from "lucide-react";

// ---------------------------------------------------------------------------
// "The four sensors, in detail" — the dense per-outcome validity cards.
// Supporting reference material, moved to the bottom of the page (below the
// interactive Proving Ground and the raw estimator).
// ---------------------------------------------------------------------------

function Pill({ label, pass }: { label: string; pass: boolean }) {
  const Icon = pass ? Check : AlertTriangle;
  const cls = pass
    ? "bg-pass-soft text-pass border-pass/30"
    : "bg-caveat-soft text-caveat border-caveat/40";
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-medium ${cls}`}
    >
      <Icon className="h-3 w-3" aria-hidden />
      <span>
        {label} · {pass ? "pass" : "flag"}
      </span>
    </span>
  );
}

export function SensorsDetail() {
  return (
    <section id="sensors" className="scroll-mt-8 border-b border-border bg-paper">
      <div className="px-6 py-16 sm:px-10 sm:py-20 lg:px-14">
        <SectionHeader
          num="04"
          label="Reference"
          title="The four sensors, in detail"
          description="Each “sensor” is a physiological outcome. For every one we check three things: can the pipeline recover the hidden effect, correctly find nothing when there's nothing, and find nothing in a built-in negative control (HC users)."
        />

        <div className="mt-10 grid gap-4 lg:grid-cols-2">
          {validityResults.map((r, i) => (
            <motion.article
              key={r.outcome}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: "-80px" }}
              transition={{ duration: 0.45, delay: i * 0.09, ease: "easeOut" }}
              className="relative overflow-hidden rounded-lg border border-border bg-card"
            >
              <div className="border-b border-border bg-secondary/60 px-5 py-3">
                <div className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3">
                  <code className="min-w-0 truncate font-mono text-sm font-medium text-foreground">
                    {r.outcome}
                  </code>
                  {r.isCanonical && (
                    <span className="shrink-0 rounded-sm border border-border-strong px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
                      canonical
                    </span>
                  )}
                </div>
              </div>
              <div className="px-5 py-4">
                <div className="grid grid-cols-2 gap-4 border-b border-border pb-4">
                  <div>
                    <div className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
                      recovered
                    </div>
                    <div className="mt-1 font-mono text-lg font-semibold text-foreground">
                      {r.recoveredValue}{" "}
                      <span className="text-xs font-normal text-muted-foreground">
                        {r.unitLabel}
                      </span>
                    </div>
                  </div>
                  <div>
                    <div className="font-mono text-[10px] uppercase tracking-[0.14em] text-muted-foreground">
                      injected truth
                    </div>
                    <div className="mt-1 font-mono text-lg font-semibold text-foreground">
                      {r.truthValue}{" "}
                      <span className="text-xs font-normal text-muted-foreground">
                        {r.unitLabel}
                      </span>
                    </div>
                  </div>
                </div>
                <div className="mt-4 flex flex-wrap gap-2">
                  <Pill label="recovery" pass={r.recoveryPass} />
                  <Pill label="null" pass={r.nullPass} />
                  <Pill label="hc subgroup" pass={r.hcSubgroupPass} />
                </div>
                {r.nullCaveat && (
                  <div className="mt-4 flex gap-3 rounded-md border border-caveat/30 bg-caveat-soft/60 p-3">
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-caveat" aria-hidden />
                    <p className="text-xs leading-relaxed text-foreground">{r.nullCaveat}</p>
                  </div>
                )}
              </div>
            </motion.article>
          ))}
        </div>
      </div>
    </section>
  );
}
