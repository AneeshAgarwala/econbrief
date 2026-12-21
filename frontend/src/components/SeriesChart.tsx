"use client";

import { VegaEmbed } from "react-vega";

/** Renders a Vega-Lite spec built by the API (Architecture.md §4.2). */
export function SeriesChart({ spec }: { spec: Record<string, unknown> }) {
  const description = typeof spec.description === "string" ? spec.description : "Chart";
  return (
    <VegaEmbed
      spec={spec}
      options={{ actions: false, renderer: "svg" }}
      role="img"
      aria-label={description}
      className="w-full"
    />
  );
}
