import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  apiGet,
  apiSend,
  type BriefCreate,
  type BriefDetail,
  type BriefFromComparison,
  briefPath,
  briefSeriesPath,
  type BriefSummary,
  type BriefUpdate,
  comparePath,
  type ComparisonDetail,
  type ComparisonSummary,
  getComparisonObservations,
  getObservations,
  type IndicatorDetail,
  type IndicatorSummary,
  type SearchResults,
  type SeriesChoice,
  type SeriesOption,
  type ThemeDetail,
  type ThemeSummary,
  type Transformation,
} from "./client";

export function useThemes() {
  return useQuery({ queryKey: ["themes"], queryFn: () => apiGet<ThemeSummary[]>("/themes") });
}

export function useTheme(themeId: string) {
  return useQuery({
    queryKey: ["themes", themeId],
    queryFn: () => apiGet<ThemeDetail>(`/themes/${encodeURIComponent(themeId)}`),
  });
}

/** One indicator for each theme, for the home page. */
export function useKeyIndicators() {
  return useQuery({
    queryKey: ["indicators", { key: true }],
    queryFn: () => apiGet<IndicatorSummary[]>("/indicators/key"),
  });
}

export function useIndicator(indicatorId: string) {
  return useQuery({
    queryKey: ["indicators", indicatorId],
    queryFn: () => apiGet<IndicatorDetail>(`/indicators/${encodeURIComponent(indicatorId)}`),
  });
}

export function useSearch(query: string) {
  const q = query.trim();
  return useQuery({
    queryKey: ["search", q],
    queryFn: () => apiGet<SearchResults>("/indicators/search", { q }),
    enabled: q.length > 0,
  });
}

export function useObservations(
  seriesId: string,
  start: string | null,
  end: string | null,
  transform: Transformation = "level",
) {
  return useQuery({
    queryKey: ["observations", seriesId, start, end, transform],
    queryFn: () => getObservations(seriesId, start, end, transform),
    // Keep the current chart on screen while a new range loads.
    placeholderData: keepPreviousData,
  });
}

/** The predefined comparisons that include an indicator (Spec.md COMP-1). */
export function useIndicatorComparisons(indicatorId: string) {
  return useQuery({
    queryKey: ["comparisons", { indicator: indicatorId }],
    queryFn: () => apiGet<ComparisonSummary[]>("/comparisons", { indicator: indicatorId }),
  });
}

export function useComparisons() {
  return useQuery({
    queryKey: ["comparisons"],
    queryFn: () => apiGet<ComparisonSummary[]>("/comparisons"),
  });
}

export function useComparison(comparisonId: string) {
  return useQuery({
    queryKey: ["comparisons", comparisonId],
    queryFn: () => apiGet<ComparisonDetail>(`/comparisons/${encodeURIComponent(comparisonId)}`),
  });
}

/** Every series, for the comparison picker (Spec.md COMP-5). */
export function useSeriesList() {
  return useQuery({ queryKey: ["series"], queryFn: () => apiGet<SeriesOption[]>("/series") });
}

export function useCustomComparison(seriesIds: string[]) {
  return useQuery({
    queryKey: ["compare", seriesIds],
    queryFn: () => apiGet<ComparisonDetail>(comparePath(seriesIds)),
    enabled: seriesIds.length >= 2,
    // Keep the current chart, and its chosen range, while a changed selection loads.
    placeholderData: keepPreviousData,
  });
}

export function useComparisonObservations(
  path: string,
  view: string,
  start: string | null,
  end: string | null,
) {
  return useQuery({
    queryKey: ["comparison-observations", path, view, start, end],
    queryFn: () => getComparisonObservations(path, view, start, end),
    enabled: view !== "",
    placeholderData: keepPreviousData,
  });
}

export function useBriefs() {
  return useQuery({
    queryKey: ["briefs"],
    queryFn: () => apiGet<BriefSummary[]>("/briefs"),
    staleTime: 0, // the user's own work, so never show an old copy
  });
}

export function useBrief(briefId: string) {
  return useQuery({
    queryKey: ["briefs", briefId],
    queryFn: () => apiGet<BriefDetail>(briefPath(briefId)),
    staleTime: 0,
    // Refreshing in the background would compete with text being typed.
    refetchOnWindowFocus: false,
  });
}

export function useCreateBrief() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (view: BriefCreate | BriefFromComparison) =>
      apiSend<BriefDetail>(
        "POST",
        "series_id" in view ? "/briefs" : "/briefs/from-comparison",
        view,
      ),
    onSuccess: (brief) => client.setQueryData(["briefs", brief.id], brief),
  });
}

export function useUpdateBrief(briefId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (changes: BriefUpdate) =>
      apiSend<BriefDetail>("PATCH", briefPath(briefId), changes),
    onSuccess: (brief) => client.setQueryData(["briefs", briefId], brief),
  });
}

export function useAddBriefSeries(briefId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (choice: SeriesChoice) =>
      apiSend<BriefDetail>("POST", `${briefPath(briefId)}/series`, choice),
    onSuccess: (brief) => client.setQueryData(["briefs", briefId], brief),
  });
}

export function useRemoveBriefSeries(briefId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (choice: SeriesChoice) =>
      apiSend<BriefDetail>("DELETE", briefSeriesPath(briefId, choice)),
    onSuccess: (brief) => client.setQueryData(["briefs", briefId], brief),
  });
}

export function useDraftFacts(briefId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => apiSend<BriefDetail>("POST", `${briefPath(briefId)}/draft`),
    onSuccess: (brief) => client.setQueryData(["briefs", briefId], brief),
  });
}

export function useDeleteBrief() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (briefId: string) => apiSend<undefined>("DELETE", briefPath(briefId)),
    onSuccess: () => client.invalidateQueries({ queryKey: ["briefs"], exact: true }),
  });
}
