import { defineTool } from "@lovable.dev/mcp-js";
import { limitations, dataSources } from "@/data/benchmarkData";

export default defineTool({
  name: "get_limitations",
  title: "Get limitations and data sources",
  description:
    "Return the documented HeatCycle benchmark limitations and the real data sources (Open-Meteo ERA5, CDC BRFSS) with their licenses.",
  inputSchema: {},
  annotations: { readOnlyHint: true, idempotentHint: true, openWorldHint: false },
  handler: () => {
    const data = { limitations, dataSources };
    return {
      content: [{ type: "text", text: JSON.stringify(data, null, 2) }],
      structuredContent: data,
    };
  },
});
