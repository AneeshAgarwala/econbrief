"use client";

import dynamic from "next/dynamic";
import { useMemo } from "react";

import { useNarrow } from "@/lib/use-narrow";

// Browser only: importing Vega-Lite adds a global Set.prototype.toJSON, which on the server
// breaks how React serialises Next.js's own page data.
const VegaEmbed = dynamic(() => import("react-vega").then((m) => m.VegaEmbed), { ssr: false });

type Spec = Record<string, unknown>;
type Layer = { name?: string; mark?: { text?: string | string[] } };
type LegendItem = { label: string; colour: string; dash: number[] };

// Layer names set by the API (backend/app/services/charts.py).
const SOURCE_LAYER = "source";
const LABEL_LAYER = "label-";

const lines = (text: string | string[] | undefined) =>
  text === undefined ? [] : Array.isArray(text) ? text : [text];

/**
 * Take the title and source out of the spec, to show as text that wraps. Vega does not wrap
 * text, and would shrink the plot to make room for it. A narrow screen has no room for direct
 * labels either, so they give way to a legend.
 */
function split(spec: Spec, narrow: boolean) {
  const { title, usermeta, ...rest } = spec;
  const chart: Spec = { ...rest, background: "transparent" };
  const heading = title as { text?: string; subtitle?: string | string[] } | undefined;
  const layers = spec.layer as Layer[] | undefined;
  if (layers) {
    chart.layer = layers.filter(
      (l) => l.name !== SOURCE_LAYER && !(narrow && l.name?.startsWith(LABEL_LAYER)),
    );
  }
  return {
    chart,
    title: heading?.text,
    subtitle: lines(heading?.subtitle),
    source: lines(layers?.find((l) => l.name === SOURCE_LAYER)?.mark?.text),
    legend: narrow ? ((usermeta as { legend?: LegendItem[] } | undefined)?.legend ?? []) : [],
  };
}

/**
 * Renders a Vega-Lite spec built by the API (Architecture.md §4.2). The background is
 * transparent, so that the chart always sits on the page's own colour.
 */
export function SeriesChart({ spec }: { spec: Spec }) {
  const narrow = useNarrow();
  const { chart, title, subtitle, source, legend } = useMemo(
    () => split(spec, narrow),
    [spec, narrow],
  );
  const description = typeof spec.description === "string" ? spec.description : "Chart";
  return (
    <figure className="panel flex flex-col gap-2">
      {title && (
        <figcaption>
          <p className="font-display text-lg leading-snug font-semibold">{title}</p>
          {subtitle.map((line) => (
            <p key={line} className="text-xs text-muted">
              {line}
            </p>
          ))}
        </figcaption>
      )}
      {legend.length > 0 && (
        <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs">
          {legend.map(({ label, colour, dash }) => (
            <li key={label} className="flex items-center gap-1.5">
              <svg width="24" height="4" aria-hidden="true">
                <line
                  x2="24"
                  y1="2"
                  y2="2"
                  stroke={colour}
                  strokeWidth="2"
                  strokeDasharray={dash.join(" ")}
                />
              </svg>
              {label}
            </li>
          ))}
        </ul>
      )}
      <VegaEmbed
        spec={chart}
        options={{ actions: false, renderer: "svg" }}
        role="img"
        aria-label={description}
        className="w-full"
      />
      {source.length > 0 && (
        <div className="text-xs text-muted">
          {source.map((line) => (
            <p key={line}>{line}</p>
          ))}
        </div>
      )}
    </figure>
  );
}
