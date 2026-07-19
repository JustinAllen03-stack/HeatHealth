import { Github, ExternalLink, FileText, Scale } from "lucide-react";
import { GITHUB_URL, dataSources } from "@/data/benchmarkData";
import { SectionHeader } from "./SectionHeader";

export function GetTheData() {
  return (
    <section id="get-the-data" className="scroll-mt-8 bg-paper">
      <div className="px-6 py-16 sm:px-10 sm:py-20 lg:px-14">
        <SectionHeader
          num="06"
          label="Release"
          title="Get the data"
          description="Released as reusable infrastructure — code under MIT, data outputs under CC BY 4.0 — intended for researchers to extend with real hormone-verified physiological data as it becomes available."
        />

        <div className="mt-8 flex flex-wrap gap-2">
          <LinkBtn href={GITHUB_URL} icon={<Github className="h-3.5 w-3.5" />} label="View on GitHub" />
          <LinkBtn
            href={`${GITHUB_URL}/blob/main/data/processed/DATASHEET.md`}
            icon={<FileText className="h-3.5 w-3.5" />}
            label="Read the datasheet"
          />
          <LinkBtn
            href={`${GITHUB_URL}/blob/main/eval_report.md`}
            icon={<FileText className="h-3.5 w-3.5" />}
            label="Read the eval report"
          />
          <LinkBtn
            href={`${GITHUB_URL}/blob/main/LICENSE`}
            icon={<Scale className="h-3.5 w-3.5" />}
            label="License"
          />
        </div>

        <div className="mt-12 rounded-lg border border-border bg-card">
          <div className="grid grid-cols-[minmax(0,1fr)_auto] items-baseline gap-3 border-b border-border px-5 py-4">
            <h3 className="min-w-0 truncate font-mono text-sm font-medium text-foreground">
              Data sources
            </h3>
            <span className="shrink-0 font-mono text-[10px] uppercase tracking-[0.16em] text-real">
              Real
            </span>
          </div>
          <div className="hidden md:block">
            <table className="w-full text-sm">
              <thead className="border-b border-border text-left">
                <tr>
                  <th className="px-5 py-3 font-mono text-[10px] uppercase tracking-[0.14em] font-medium text-muted-foreground">
                    Source
                  </th>
                  <th className="px-5 py-3 font-mono text-[10px] uppercase tracking-[0.14em] font-medium text-muted-foreground">
                    Role
                  </th>
                  <th className="px-5 py-3 font-mono text-[10px] uppercase tracking-[0.14em] font-medium text-muted-foreground">
                    License
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {dataSources.map((s) => (
                  <tr key={s.name}>
                    <td className="px-5 py-4 align-top font-mono text-sm font-medium text-foreground">
                      <span
                        className="mr-2 inline-block h-2 w-2 rounded-full bg-real align-middle"
                        aria-hidden
                      />
                      {s.name}
                    </td>
                    <td className="px-5 py-4 align-top text-sm text-muted-foreground">{s.role}</td>
                    <td className="px-5 py-4 align-top font-mono text-xs text-muted-foreground">
                      {s.license}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <ul className="divide-y divide-border md:hidden">
            {dataSources.map((s) => (
              <li key={s.name} className="px-5 py-4">
                <div className="flex items-start gap-2">
                  <span className="mt-1.5 inline-block h-2 w-2 rounded-full bg-real" aria-hidden />
                  <div className="min-w-0">
                    <div className="font-mono text-sm font-medium text-foreground">{s.name}</div>
                    <div className="mt-1 text-sm text-muted-foreground">{s.role}</div>
                    <div className="mt-1 font-mono text-[11px] text-muted-foreground">
                      License: {s.license}
                    </div>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <footer className="border-t border-border">
        <div className="grid grid-cols-1 gap-3 px-6 py-8 sm:px-10 lg:px-14 md:grid-cols-[minmax(0,1fr)_auto] md:items-center">
          <p className="font-mono text-[11px] text-muted-foreground">
            Synthetic physiology. Real weather and demographic marginals. Not for clinical or
            individual use.
          </p>
          <p className="font-mono text-[11px] text-muted-foreground md:text-right">
            © HeatCycle contributors · Code MIT · Data CC BY 4.0
          </p>
        </div>
      </footer>
    </section>
  );
}

function LinkBtn({ href, icon, label }: { href: string; icon: React.ReactNode; label: string }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      className="inline-flex items-center gap-1.5 rounded-md border border-border bg-background px-3.5 py-2 text-sm text-foreground transition-colors hover:bg-muted"
    >
      {icon}
      {label}
      <ExternalLink className="h-3 w-3 text-muted-foreground" aria-hidden />
    </a>
  );
}
