import type { LatestValue } from "./api/client";

/** Group the integer part of an exact decimal string in thousands, keeping every digit. */
export function groupThousands(value: string): string {
  const negative = value.startsWith("-");
  const unsigned = negative ? value.slice(1) : value;
  const [whole = "", fraction] = unsigned.split(".");
  const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return `${negative ? "-" : ""}${grouped}${fraction === undefined ? "" : `.${fraction}`}`;
}

/**
 * Show a value with its unit, at the precision the source published.
 * The value arrives as exact decimal text and is never converted to a float.
 */
export function formatValue(value: string, unit: string): string {
  const v = groupThousands(value);
  switch (unit) {
    case "%":
      return `${v}%`;
    case "% p.a.":
      return `${v}% p.a.`;
    case "$":
      return v.startsWith("-") ? `-$${v.slice(1)}` : `$${v}`;
    case "$ million":
      return `${v.startsWith("-") ? `-$${v.slice(1)}` : `$${v}`} million`;
    case "index":
      return `${v} index points`;
    default:
      return unit.endsWith(" ('000)")
        ? `${v} thousand ${unit.slice(0, -" ('000)".length)}`
        : `${v} ${unit}`;
  }
}

/**
 * A value to read beside the default one: its unit, basis and period, e.g.
 * '4.9% monthly, October 2026' or '1.9% on a year earlier'.
 */
export function formatAlso(v: LatestValue, mainPeriod: string | undefined): string {
  const basis = v.calculated ? "on a year earlier" : frequencyLabel(v.frequency);
  const period = v.period_label === mainPeriod ? "" : `, ${v.period_label}`;
  return `${formatValue(v.display_value, v.unit)} ${basis}${period}`;
}

const DATE_FORMAT = new Intl.DateTimeFormat("en-AU", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});

/** '17 Dec 2026' from an ISO date or UTC timestamp. */
export function formatDate(iso: string): string {
  return DATE_FORMAT.format(new Date(iso.length === 10 ? `${iso}T00:00:00Z` : iso));
}

const FREQUENCIES: Record<string, string> = { M: "monthly", Q: "quarterly" };

export function frequencyLabel(code: string): string {
  return FREQUENCIES[code] ?? code;
}
