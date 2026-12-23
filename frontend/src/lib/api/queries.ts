import { keepPreviousData, useQuery } from "@tanstack/react-query";

import {
  apiGet,
  getObservations,
  type IndicatorDetail,
  type SearchResults,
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
