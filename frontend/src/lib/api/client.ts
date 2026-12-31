import type { components } from "./schema";

type Schemas = components["schemas"];

export type ThemeSummary = Schemas["ThemeSummary"];
export type ThemeDetail = Schemas["ThemeDetail"];
export type IndicatorSummary = Schemas["IndicatorSummary"];
export type IndicatorDetail = Schemas["IndicatorDetail"];
export type SeriesInfo = Schemas["SeriesInfo"];
export type Guidance = Schemas["Guidance"];
export type Reference = Schemas["Reference"];
export type LatestValue = Schemas["LatestValue"];
export type SearchResults = Schemas["SearchResults"];
export type SeriesObservations = Schemas["SeriesObservations"];
export type ObservationRow = Schemas["ObservationRow"];
export type Transformation = Schemas["Transformation"];
export type ComparisonSummary = Schemas["ComparisonSummary"];
export type ComparisonDetail = Schemas["ComparisonDetail"];
export type ComparisonView = Schemas["ComparisonView"];
export type ComparisonObservations = Schemas["ComparisonObservations"];
export type CombinedTable = Schemas["CombinedTable"];
export type BriefSummary = Schemas["BriefSummary"];
export type BriefDetail = Schemas["BriefDetail"];
export type BriefSection = Schemas["BriefSection"];
export type BriefItem = Schemas["BriefItem"];
export type ItemPosition = Schemas["ItemPosition"];
export type BriefCreate = Schemas["BriefCreate"];
export type BriefFromComparison = Schemas["BriefFromComparison"];
export type BriefSeries = Schemas["BriefSeries"];
export type SeriesChoice = Schemas["SeriesChoice"];
/** Anything left out of an update stays as it is. */
export type BriefUpdate = Partial<Schemas["BriefUpdate"]>;
export type SeriesOption = Schemas["SeriesOption"];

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
  return (await request(url)).json() as Promise<T>;
}

/** Create, change or delete a resource. Returns undefined when there is nothing to return. */
export async function apiSend<T>(
  method: "POST" | "PATCH" | "DELETE",
  path: string,
  body?: unknown,
): Promise<T> {
  const response = await request(new URL(path, API_URL), {
    method,
    ...(body !== undefined && {
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  });
  return (response.status === 204 ? undefined : await response.json()) as T;
}

async function request(url: URL, init?: RequestInit): Promise<Response> {
  let response: Response;
  try {
    response = await (init ? fetch(url, init) : fetch(url));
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
  return response;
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

/** API path of a predefined comparison's data. */
export function comparisonPath(comparisonId: string): string {
  return `/comparisons/${encodeURIComponent(comparisonId)}/observations`;
}

/** API path for chosen series (Spec.md COMP-5): the views, their data or the Excel export. */
export function comparePath(
  seriesIds: string[],
  resource: "" | "/observations" | "/export.xlsx" = "",
): string {
  const query = new URLSearchParams(seriesIds.map((id) => ["series", id]));
  return `/compare${resource}?${query}`;
}

/** Link to the Excel export of chosen series, as shown (Spec.md COMP-6). */
export function excelUrl(
  seriesIds: string[],
  view: string,
  start: string | null,
  end: string | null,
): string {
  const url = new URL(comparePath(seriesIds, "/export.xlsx"), API_URL);
  for (const [key, value] of Object.entries({ view, ...viewParams(start, end, "level") })) {
    url.searchParams.set(key, value);
  }
  return url.toString();
}

/** Link to the chart shown as an image. `path` is the observations path of its data. */
export function chartUrl(
  path: string,
  format: "png" | "svg",
  start: string | null,
  end: string | null,
  extra: { view?: string; transform?: Transformation; part?: number } = {},
): string {
  const url = new URL(path.replace("/observations", `/chart.${format}`), API_URL);
  const params = viewParams(start, end, extra.transform ?? "level");
  if (extra.view) params.view = extra.view;
  if (extra.part && extra.part > 1) params.part = String(extra.part);
  for (const [key, value] of Object.entries(params)) url.searchParams.set(key, value);
  return url.toString();
}

export function briefPath(briefId: string): string {
  return `/briefs/${encodeURIComponent(briefId)}`;
}

/** API path of one series in a brief. A % change is a different entry from the published values. */
export function briefSeriesPath(briefId: string, { series_id, transform }: SeriesChoice): string {
  const query = new URLSearchParams({ transform });
  return `${briefPath(briefId)}/series/${encodeURIComponent(series_id)}?${query}`;
}

/** Link to a brief as Markdown, zipped with its charts and data (Spec.md BRIEF-4). */
export function briefExportUrl(briefId: string): string {
  return new URL(`${briefPath(briefId)}/export.zip`, API_URL).toString();
}

/** `path` is an observations path from comparisonPath or comparePath. */
export function getComparisonObservations(
  path: string,
  view: string,
  start: string | null,
  end: string | null,
) {
  return apiGet<ComparisonObservations>(path, { view, ...viewParams(start, end, "level") });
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
