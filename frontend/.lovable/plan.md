# HeatCycle Benchmark Site — Build Plan

Single-page, frontend-only research showcase. No backend, no auth, no Cloud. All data lives in one typed file for later backend swap.

## Files to create

1. **`src/data/benchmarkData.ts`** — exact typed exports from the spec (`siteStats`, `validityResults`, `cities`, `cohortSummary`, `limitations`, `dataSources`). This is the single seam for a future backend.

2. **`src/components/heatcycle/`** — one component per section, all reading from `benchmarkData.ts`:
   - `StickyNav.tsx` — wordmark + `Thermometer` icon, anchor links (Validity, How it works, Explore the data, Limitations, Get the data), GitHub button. Smooth-scroll via `scrollIntoView`.
   - `Hero.tsx` — H1, subhead, muted caption line, 4-column stat card row, primary + secondary CTA.
   - `ValiditySection.tsx` — one card per `validityResults` entry with monospace outcome, canonical badge, recovery/null/hc-subgroup pill badges (green pass / amber fail), inline visible `nullCaveat` paragraph. Horizontal Recharts BarChart showing `(recovered/truth)*100` with x-domain [90,110] and reference line at 100.
   - `HowItWorks.tsx` — 4-step pipeline cards with `ArrowRight`/`ArrowDown` connectors, provenance color accents, reusable legend.
   - `ExploreData.tsx` — two-column: city pills colored by climate family (4 distinct light backgrounds outside blue/purple/green/amber), cohort summary labeled list.
   - `LimitationsSection.tsx` — plain stacked blocks (bold title + body), no cards.
   - `GetTheData.tsx` — paragraph, ghost link buttons, `dataSources` table, footer bar with repeated disclaimer + copyright.
   - `ProvenanceLegend.tsx` — shared blue/purple dot legend.

3. **`src/routes/index.tsx`** — replace placeholder. Render `<StickyNav />` + all sections in order with `id` anchors. Set `scroll-mt` for sticky-nav offset.

4. **`src/routes/__root.tsx`** — update `head()` with real title/description/og/twitter:
   - Title: "HeatCycle — Open benchmark for heat-strain and menstrual cycle phase"
   - Description: research-focused, under 160 chars.

5. **`src/styles.css`** — extend `:root` with semantic tokens: `--provenance-real` (blue), `--provenance-synthetic` (purple), `--status-pass` (green), `--status-caveat` (amber), plus 4 climate-family neutrals (sand, coral, sage, mist — outside the reserved palette). Register in `@theme inline` as `--color-*`. Keep flat design: no gradients, no shadows beyond thin borders, 12px radius (`--radius: 0.75rem`).

## Design rules enforced

- Flat, neutral gray/off-white background, dark slate text. One sans-serif family, two weights, ≤3 heading sizes.
- Blue = real data provenance; purple = synthetic; green = pass; amber = the single documented caveat.
- Every chart has legend + axis labels; provenance never distinguished by color alone (paired badges/labels).
- `lucide-react` icons only (`Thermometer`, `ArrowRight`, `ArrowDown`, `ExternalLink`, `Check`, `AlertTriangle`, `Github`). No emoji anywhere.
- Recharts only, single horizontal bar chart in Validity section.
- No stock photos, no hero illustration of people.
- Disclaimer "Synthetic physiology. Not for clinical or individual use." appears near top (hero caption) and in footer.
- Never second-person about the user's body; population-level language throughout.
- No invented numbers — every value comes from `benchmarkData.ts`.

## Excluded (per spec)

No login, pricing, testimonials, trusted-by logos, stock imagery, newsletter, chat widget, emoji, database/Cloud/Supabase, analytics.

## Technical notes

- `bun add recharts` (lucide-react and shadcn already present).
- Smooth-scroll: `html { scroll-behavior: smooth; }` + `scroll-mt-20` on section wrappers to clear sticky nav.
- GitHub URL placeholder: `https://github.com/JustinAllen03-stack/HeatHealth` (opens in new tab with `rel="noreferrer"`).
- Comma-format `participantDays` with `toLocaleString()`.
- Bar chart: compute `(recoveredValue / truthValue) * 100`, round 1 decimal, y-axis outcome names, x-axis [90,110], `ReferenceLine x={100}`, single green fill, values labeled on bars.
- Climate pill palette uses 4 light neutral tints registered as tokens so they stay outside semantic-color meaning.
