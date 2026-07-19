import { defineTool } from "@lovable.dev/mcp-js";
import { siteStats } from "@/data/benchmarkData";

export default defineTool({
  name: "get_site_stats",
  title: "Get site stats",
  description:
    "Return the top-line HeatCycle benchmark stats: city count, weather year range, participant days, and validity tests passed.",
  inputSchema: {},
  annotations: { readOnlyHint: true, idempotentHint: true, openWorldHint: false },
  handler: () => ({
    content: [{ type: "text", text: JSON.stringify(siteStats, null, 2) }],
    structuredContent: { ...siteStats },
  }),
});
