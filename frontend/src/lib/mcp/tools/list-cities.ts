import { defineTool } from "@lovable.dev/mcp-js";
import { cities, cityHeatwaveData } from "@/data/benchmarkData";

export default defineTool({
  name: "list_cities",
  title: "List cities",
  description:
    "List all 12 benchmark cities with climate type, coordinates, and 2020-2025 heatwave day counts (absolute threshold and per-city percentile) plus yearly breakdown.",
  inputSchema: {},
  annotations: { readOnlyHint: true, idempotentHint: true, openWorldHint: false },
  handler: () => {
    const merged = cities.map((c) => {
      const hw = cityHeatwaveData.find((h) => h.name === c.name);
      return { ...c, ...(hw ?? {}) };
    });
    return {
      content: [{ type: "text", text: JSON.stringify(merged, null, 2) }],
      structuredContent: { cities: merged },
    };
  },
});
