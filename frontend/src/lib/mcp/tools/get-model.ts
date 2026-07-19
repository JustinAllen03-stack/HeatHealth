import { defineTool } from "@lovable.dev/mcp-js";
import { modelCoefficients, modelSummary, cohortSummary } from "@/data/benchmarkData";

export default defineTool({
  name: "get_model",
  title: "Get model summary",
  description:
    "Return the HeatCycle mixed-effects model: formula, sample sizes, cohort composition, and every coefficient with 95% CI across recovery, null, and HC-subgroup tests.",
  inputSchema: {},
  annotations: { readOnlyHint: true, idempotentHint: true, openWorldHint: false },
  handler: () => {
    const data = { modelSummary, cohortSummary, coefficients: modelCoefficients };
    return {
      content: [{ type: "text", text: JSON.stringify(data, null, 2) }],
      structuredContent: data,
    };
  },
});
