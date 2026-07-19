import { defineMcp } from "@lovable.dev/mcp-js";
import getSiteStats from "./tools/get-site-stats";
import getValidityResults from "./tools/get-validity-results";
import listCities from "./tools/list-cities";
import getCity from "./tools/get-city";
import getModel from "./tools/get-model";
import getLimitations from "./tools/get-limitations";

export default defineMcp({
  name: "heatcycle-mcp",
  title: "HeatCycle Benchmark",
  version: "0.1.0",
  instructions:
    "Read-only access to the HeatCycle open benchmark: site stats, validity results, cities and heatwave day counts, the mixed-effects model with coefficients and 95% CIs, and documented limitations. Synthetic physiology — not for clinical or individual use.",
  tools: [getSiteStats, getValidityResults, listCities, getCity, getModel, getLimitations],
});
