import { useQuery } from "@tanstack/react-query";

import {
  apiGet,
  type IndicatorDetail,
  type SearchResults,
  type ThemeDetail,
  type ThemeSummary,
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
