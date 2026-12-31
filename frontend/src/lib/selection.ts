import type { SeriesOption } from "./api/client";

/** The API enforces the same limit (Spec.md COMP-5). */
export const MIN_SERIES = 2;

/** Why a series cannot join the selection, or null if it can. The first pick sets the rules. */
export function blockedReason(option: SeriesOption, selected: SeriesOption[]): string | null {
  const first = selected[0];
  if (!first) return null;
  if (selected.some((s) => s.id === option.id)) return "Already selected";
  if (option.type !== first.type) return `Different type: ${option.type_label}`;
  if (option.seasonal_adjustment !== first.seasonal_adjustment) {
    return `Different adjustment: ${option.seasonal_adjustment}`;
  }
  return null;
}
