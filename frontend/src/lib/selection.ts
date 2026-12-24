import type { SeriesOption } from "./api/client";

/** Limits of a comparison; the API enforces the same ones (Spec.md COMP-5). */
export const MIN_SERIES = 2;
export const MAX_SERIES = 4;

/** Why a series cannot join the selection, or null if it can. The first pick sets the rules. */
export function blockedReason(option: SeriesOption, selected: SeriesOption[]): string | null {
  const first = selected[0];
  if (!first) return null;
  if (selected.some((s) => s.id === option.id)) return "Already selected";
  if (option.type !== first.type) return `Different type: ${option.type_label}`;
  if (option.seasonal_adjustment !== first.seasonal_adjustment) {
    return `Different adjustment: ${option.seasonal_adjustment}`;
  }
  if (selected.length >= MAX_SERIES) return `${MAX_SERIES} series is the most you can compare`;
  return null;
}
