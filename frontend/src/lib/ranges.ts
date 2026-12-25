/** Date-range presets for the chart (Spec.md EXPL-1). Dates are ISO 'YYYY-MM-DD' strings. */

export type Preset = "5y" | "10y" | "20y" | "max";

export const PRESETS: { id: Preset; label: string; years: number | null }[] = [
  { id: "5y", label: "5 years", years: 5 },
  { id: "10y", label: "10 years", years: 10 },
  { id: "20y", label: "20 years", years: 20 },
  { id: "max", label: "All", years: null },
];

export const DEFAULT_PRESET: Preset = "10y";

function toMonthIndex(iso: string): number {
  const [year, month] = iso.split("-").map(Number);
  return (year ?? 0) * 12 + ((month ?? 1) - 1);
}

function fromMonthIndex(index: number): string {
  const year = Math.floor(index / 12);
  const month = (index % 12) + 1;
  return `${year}-${String(month).padStart(2, "0")}-01`;
}

/**
 * First period of a preset range ending at the latest period, so that '5 years' of a
 * monthly series is exactly 60 periods. Returns null for the full history.
 */
export function presetStart(
  latestPeriod: string | null,
  frequency: string,
  preset: Preset,
): string | null {
  const years = PRESETS.find((p) => p.id === preset)?.years ?? null;
  if (years === null || latestPeriod === null) return null;
  const step = frequency === "Q" ? 3 : 1;
  return fromMonthIndex(toMonthIndex(latestPeriod) - years * 12 + step);
}

/** 'YYYY-MM' (a month input's value) to the first day of that month, or null if it is not one. */
export function monthToDate(month: string): string | null {
  return /^\d{4}-(0[1-9]|1[0-2])$/.test(month) ? `${month}-01` : null;
}

/** First day of a month as a month input's value. */
export function dateToMonth(iso: string | null): string {
  return iso ? iso.slice(0, 7) : "";
}
