import { defineTool } from "@lovable.dev/mcp-js";
import { z } from "zod";
import { cities, cityHeatwaveData } from "@/data/benchmarkData";

export default defineTool({
  name: "get_city",
  title: "Get city detail",
  description:
    "Return climate type, coordinates, and 2020-2025 heatwave day counts (absolute + percentile + yearly) for a single city by name (e.g. 'Phoenix').",
  inputSchema: {
    name: z.string().min(1).describe("City name, matching the benchmark list (e.g. 'Phoenix', 'Seattle')."),
  },
  annotations: { readOnlyHint: true, idempotentHint: true, openWorldHint: false },
  handler: ({ name }) => {
    const needle = name.trim().toLowerCase();
    const city = cities.find((c) => c.name.toLowerCase() === needle);
    const hw = cityHeatwaveData.find((h) => h.name.toLowerCase() === needle);
    if (!city && !hw) {
      return {
        content: [{ type: "text", text: `No city named "${name}" in the benchmark.` }],
        isError: true,
      };
    }
    const data = { ...(city ?? {}), ...(hw ?? {}) };
    return {
      content: [{ type: "text", text: JSON.stringify(data, null, 2) }],
      structuredContent: data,
    };
  },
});
