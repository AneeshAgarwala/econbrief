// Synthetic API responses for tests. Values are made up and are not published figures.
import type {
  ComparisonDetail,
  ComparisonObservations,
  ComparisonView,
  IndicatorDetail,
  IndicatorSummary,
  LatestValue,
  SeriesInfo,
  SeriesObservations,
} from "@/lib/api/client";

export const unemployment: IndicatorSummary = {
  id: "unemployment-rate",
  name: "Unemployment rate",
  theme_id: "labour",
  theme_name: "Employment and the labour market",
  latest: {
    series_id: "unemployment-rate-sa",
    period_start: "2026-02-01",
    period_label: "February 2026",
    value: "4.2999",
    display_value: "4.3",
    decimals: 1,
    unit: "%",
    measure: "Rate",
    frequency: "M",
    seasonal_adjustment: "Seasonally adjusted",
    calculated: false,
  },
  also_latest: [],
};

/** A synthetic newer monthly value and a calculated change, to show beside a default one. */
export const alsoLatest: LatestValue[] = [
  { ...unemployment.latest!, series_id: "m", period_label: "March 2026", display_value: "4.4" },
  { ...unemployment.latest!, series_id: "c", display_value: "1.9", calculated: true },
];

export const employment: IndicatorSummary = {
  id: "employment",
  name: "Employed persons",
  theme_id: "labour",
  theme_name: "Employment and the labour market",
  latest: null,
  also_latest: [],
};

const abs = {
  id: "ABS",
  name: "Australian Bureau of Statistics",
  licence: "CC BY 4.0",
  attribution: "Source: ABS",
};

export const saSeries: SeriesInfo = {
  id: "unemployment-rate-sa",
  name: "Unemployment rate",
  measure: "Rate",
  unit: "%",
  unit_multiplier: 0,
  frequency: "M",
  seasonal_adjustment: "Seasonally adjusted",
  is_default: true,
  subtitle: "Rate, %, seasonally adjusted, monthly",
  source: abs,
  source_dataset: "LF",
  source_key: "SYNTHETIC.KEY.SA",
  source_url: "https://example.test/sa.csv",
  source_line: "Source: ABS, Unemployment rate (series SYNTHETIC.KEY.SA), retrieved 18 Dec 2026.",
  latest: unemployment.latest,
  last_retrieved_at: "2026-12-18T00:00:00Z",
  last_checked_at: "2026-12-21T00:00:00Z",
  update_due: false,
  citation: "Synthetic citation.",
  source_published: "2026-12-17",
  release_tag: "published-2026-12-17",
  transformations: [{ id: "level", label: "Level" }],
};

export const trendSeries: SeriesInfo = {
  ...saSeries,
  id: "unemployment-rate-trend",
  seasonal_adjustment: "Trend",
  is_default: false,
  subtitle: "Rate, %, trend, monthly",
  source_line: "Source: ABS, Unemployment rate (series SYNTHETIC.KEY.TREND).",
  source_key: "SYNTHETIC.KEY.TREND",
  source_url: "https://example.test/trend.csv",
  latest: null,
  last_retrieved_at: null,
  source_published: null,
  release_tag: null,
};

export const unemploymentDetail: IndicatorDetail = {
  id: "unemployment-rate",
  name: "Unemployment rate",
  description: "Unemployed people as a share of the labour force.",
  theme_id: "labour",
  theme_name: "Employment and the labour market",
  series: [saSeries, trendSeries],
  also_latest: [],
  guidance: {
    definition: "Synthetic definition.",
    release_timing: "Synthetic timing.",
    data_origin: null,
    context: "Synthetic context.",
    breaks: [
      {
        start: "2020-04-01",
        period_label: "April 2020",
        label: "Synthetic break",
        note: "Synthetic break note.",
        series_ids: ["unemployment-rate-trend"],
      },
    ],
    references: [
      {
        title: "Synthetic methodology",
        publisher: "Synthetic publisher",
        url: "https://example.test/method",
        archive_url: "https://example.test/archive",
      },
    ],
    awaiting_review: true,
  },
};

/** A synthetic index series that offers % changes. */
export const indexSeries: SeriesInfo = {
  ...saSeries,
  id: "synthetic-index-q",
  name: "Synthetic index",
  measure: "Index",
  unit: "index",
  frequency: "Q",
  seasonal_adjustment: "Original",
  subtitle: "Index, index, original, quarterly",
  transformations: [
    { id: "level", label: "Level" },
    { id: "pct_change_previous", label: "% change on previous quarter" },
    { id: "pct_change_year", label: "% change on a year earlier" },
  ],
};

export function observationsFor(
  series: SeriesInfo,
  rows: SeriesObservations["observations"],
  transformation: SeriesObservations["transformation"] = { id: "level", label: "Level" },
): SeriesObservations {
  const level = transformation.id === "level";
  return {
    series,
    indicator_id: "unemployment-rate",
    indicator_name: "Unemployment rate",
    start: null,
    end: null,
    transformation,
    unit: level ? series.unit : "%",
    subtitle: level ? series.subtitle : `${transformation.label}, %, synthetic`,
    note: level ? null : "Calculated by EconBrief from the published values.",
    observations: rows,
    chart: {
      description: `Synthetic chart of ${series.id}${level ? "" : ` (${transformation.id})`}`,
    },
  };
}

export const twoRows: SeriesObservations["observations"] = [
  {
    period_start: "2026-01-01",
    period_label: "January 2026",
    value: "4.1",
    display_value: "4.1",
    release_tag: "retrieved-2026-12-01T0000Z",
  },
  {
    period_start: "2026-02-01",
    period_label: "February 2026",
    value: "4.2999",
    display_value: "4.3",
    release_tag: "published-2026-12-17",
  },
];

const sharedView: ComparisonView = {
  id: "published",
  label: "As published",
  axes: "shared",
  members: [
    {
      label: "Synthetic index",
      indicator_id: "synthetic-index",
      indicator_name: "Synthetic index indicator",
      series: indexSeries,
      transformation: { id: "level", label: "Level" },
      unit: "index",
      subtitle: indexSeries.subtitle,
      note: null,
    },
    {
      label: "Unemployment rate",
      indicator_id: "unemployment-rate",
      indicator_name: "Unemployment rate",
      series: saSeries,
      transformation: { id: "level", label: "Level" },
      unit: "%",
      subtitle: saSeries.subtitle,
      note: null,
    },
  ],
  shared_start: "2021-01-01",
  latest: "2026-02-01",
  warning: null,
  frequency_note: "Each series is shown at its own frequency. Nothing is resampled.",
};

const dualView: ComparisonView = {
  ...sharedView,
  id: "levels",
  label: "Levels, two axes",
  axes: "dual",
  members: sharedView.members.map((m) => ({
    ...m,
    transformation: { id: "pct_change_year", label: "% change on a year earlier" },
    note: "Calculated by EconBrief from the published values.",
  })),
  warning: "These series use different units, so each has its own axis.",
  frequency_note: null,
};

export const comparisonDetail: ComparisonDetail = {
  id: "synthetic-comparison",
  name: "Synthetic index vs unemployment rate",
  views: [sharedView, dualView],
  context_note: "Synthetic context note.",
  references: [
    {
      title: "Synthetic explainer",
      publisher: "Synthetic publisher",
      url: "https://example.test/explainer",
      archive_url: null,
    },
  ],
  awaiting_review: true,
};

export function comparisonData(
  view: ComparisonView,
  rows: SeriesObservations["observations"],
): ComparisonObservations {
  return {
    id: comparisonDetail.id,
    name: comparisonDetail.name,
    view,
    start: view.shared_start,
    end: null,
    members: view.members.map((m) => ({
      label: m.label,
      series_id: m.series.id,
      observations: rows,
    })),
    charts: [{ description: `Synthetic comparison chart (${view.id})` }],
    tables: [
      {
        frequency: "M",
        columns: view.members.map((m) => ({
          label: m.label,
          unit: m.unit,
          subtitle: m.subtitle,
        })),
        rows: [...rows].reverse().map((r) => ({
          period_start: r.period_start,
          period_label: r.period_label,
          values: view.members.map((_, i) => (i === 0 ? r.display_value : null)),
        })),
        total_periods: rows.length,
      },
    ],
  };
}
