# HeatCycle frontend

Research showcase site for the HeatCycle benchmark. Built with Vite, TanStack
Start, React, and Tailwind. Originally scaffolded in Lovable.

This package lives beside the Python benchmark library (`src/heatcycle/`) and
does not depend on it at runtime. Display data is typed in
`src/data/benchmarkData.ts` and populated from the Python datasets via:

```bash
# from repo root
python scripts/sync_frontend_data.py
```

That writes `src/data/generatedFromBackend.ts` (cities, weather heatwave
counts, real calendar flags, cohort summary, validity results from
`eval_report.md`). Re-run after regenerating cohorts or the eval report.
The predictive classifier slot stays empty until that model is ready.

## Run locally

Requires [Bun](https://bun.sh) (preferred; lockfile is `bun.lock`) or Node 20+.

> The checked-in `bun.lock` was regenerated against the public npm registry.
> The Lovable export pointed at a private cache that returns 403 outside Lovable.

```bash
bun install
bun run dev
```

Or with npm:

```bash
npm install
npm run dev
```

## Scripts

| Command | What |
|---------|------|
| `bun run dev` | Dev server |
| `bun run build` | Production build |
| `bun run preview` | Preview production build |
| `bun run lint` | ESLint |

## Repo layout note

Keep frontend work under `frontend/`. Do not move or rename the Python package
at `src/heatcycle/` — that path is the installable library.
