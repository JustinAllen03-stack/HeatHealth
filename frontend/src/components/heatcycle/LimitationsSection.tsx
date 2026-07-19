import { limitations } from "@/data/benchmarkData";
import { SectionHeader } from "./SectionHeader";

export function LimitationsSection() {
  return (
    <section id="limitations" className="scroll-mt-8 border-b border-border">
      <div className="px-6 py-16 sm:px-10 sm:py-20 lg:px-14">
        <SectionHeader
          num="05"
          label="Caveats"
          title="Limitations"
          description="Every dataset has edges. Here are ours, stated plainly."
        />
        <ol className="mt-10 max-w-3xl divide-y divide-border border-y border-border">
          {limitations.map((l, i) => (
            <li key={l.title} className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-6 py-6">
              <div className="font-mono text-xs text-muted-foreground">
                L.{String(i + 1).padStart(2, "0")}
              </div>
              <div>
                <h3 className="font-mono text-sm font-semibold text-foreground">{l.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{l.body}</p>
              </div>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
