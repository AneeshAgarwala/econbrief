// Synthetic API responses for tests. Values are made up and are not published figures.
import type { IndicatorDetail, IndicatorSummary, SeriesInfo } from "@/lib/api/client";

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
  },
};

export const employment: IndicatorSummary = {
  id: "employment",
  name: "Employed persons",
  theme_id: "labour",
  theme_name: "Employment and the labour market",
  latest: null,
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
  source: abs,
  source_dataset: "LF",
  source_key: "SYNTHETIC.KEY.SA",
  source_url: "https://example.test/sa.csv",
  latest: unemployment.latest,
  last_retrieved_at: "2026-12-18T00:00:00Z",
  source_published: "2026-12-17",
  release_tag: "published-2026-12-17",
};

export const trendSeries: SeriesInfo = {
  ...saSeries,
  id: "unemployment-rate-trend",
  seasonal_adjustment: "Trend",
  is_default: false,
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
};
