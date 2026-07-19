import { defineTool } from "@lovable.dev/mcp-js";
import { validityResults, nullResults } from "@/data/benchmarkData";

export default defineTool({
  name: "get_validity_results",
  title: "Get validity results",
  description:
    "Return the HeatCycle validity suite: recovered vs injected-truth effects for each outcome, null-cohort recovery, and HC-subgroup checks. Synthetic physiology, not for clinical use.",
  inputSchema: {},
  annotations: { readOnlyHint: true, idempotentHint: true, openWorldHint: false },
  handler: () => {
    const data = { validityResults, nullResults };
    return {
      content: [{ type: "text", text: JSON.stringify(data, null, 2) }],
      structuredContent: data,
    };
  },
});
