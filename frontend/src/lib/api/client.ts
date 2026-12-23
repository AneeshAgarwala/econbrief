import type { components } from "./schema";

type Schemas = components["schemas"];

export type ThemeSummary = Schemas["ThemeSummary"];
export type ThemeDetail = Schemas["ThemeDetail"];
export type IndicatorSummary = Schemas["IndicatorSummary"];
export type IndicatorDetail = Schemas["IndicatorDetail"];
export type SeriesInfo = Schemas["SeriesInfo"];
export type LatestValue = Schemas["LatestValue"];
export type SearchResults = Schemas["SearchResults"];
export type SeriesObservations = Schemas["SeriesObservations"];
export type ObservationRow = Schemas["ObservationRow"];
export type Transformation = Schemas["Transformation"];
export type ComparisonSummary = Schemas["ComparisonSummary"];
export type ComparisonDetail = Schemas["ComparisonDetail"];
export type ComparisonView = Schemas["ComparisonView"];
export type ComparisonObservations = Schemas["ComparisonObservations"];

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

/** An error response from the EconBrief API, or a failure to reach it. */
export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number | null,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/** GET a JSON resource from the API. */
export async function apiGet<T>(path: string, params?: Record<string, string>): Promise<T> {
  const url = new URL(path, API_URL);
  for (const [key, value] of Object.entries(params ?? {})) {
    url.searchParams.set(key, value);
  }
  let response: Response;
  try {
    response = await fetch(url);
  } catch {
    throw new ApiError("The EconBrief API could not be reached. Check that it is running.", null);
  }
  if (!response.ok) {
    let detail = `The API returned an error (HTTP ${response.status}).`;
    try {
      const body = (await response.json()) as { detail?: unknown };
      if (typeof body.detail === "string") detail = body.detail;
    } catch {
      // Keep the generic message when the body is not JSON.
    }
    throw new ApiError(detail, response.status);
  }
  return (await response.json()) as T;
}

function viewParams(
  start: string | null,
  end: string | null,
  transform: Transformation,
): Record<string, string> {
  const params: Record<string, string> = {};
  if (start) params.start = start;
  if (end) params.end = end;
  if (transform !== "level") params.transform = transform;
  return params;
}

export function getObservations(
  seriesId: string,
  start: string | null,
  end: string | null,
  transform: Transformation = "level",
) {
  return apiGet<SeriesObservations>(
    `/series/${encodeURIComponent(seriesId)}/observations`,
    viewParams(start, end, transform),
  );
}

export function getComparisonObservations(
  comparisonId: string,
  view: string,
  start: string | null,
  end: string | null,
) {
  return apiGet<ComparisonObservations>(
    `/comparisons/${encodeURIComponent(comparisonId)}/observations`,
    { view, ...viewParams(start, end, "level") },
  );
}

/** Link to the CSV download of a series over a range (Spec.md EXPL-3, EXPL-5). */
export function csvUrl(
  seriesId: string,
  start: string | null,
  end: string | null,
  transform: Transformation = "level",
): string {
  const url = new URL(`/series/${encodeURIComponent(seriesId)}/observations.csv`, API_URL);
  for (const [key, value] of Object.entries(viewParams(start, end, transform))) {
    url.searchParams.set(key, value);
  }
  return url.toString();
}
