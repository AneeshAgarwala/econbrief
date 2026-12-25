import type { ObservationRow } from "@/lib/api/client";
import { formatValue } from "@/lib/format";

/** The values behind the chart, newest first (Spec.md EXPL-2). A gap is shown as such. */
export function ObservationTable({
  rows,
  unit,
  caption,
}: {
  rows: ObservationRow[];
  unit: string;
  caption: string;
}) {
  return (
    // Focusable, so that it can be scrolled with the keyboard.
    <div
      role="region"
      aria-label={`${caption}: table`}
      tabIndex={0}
      className="max-h-96 overflow-y-auto rounded border border-zinc-200 dark:border-zinc-800"
    >
      <table className="w-full border-collapse text-left text-sm">
        <caption className="sr-only">{caption}</caption>
        <thead className="sticky top-0 bg-white dark:bg-zinc-950">
          <tr className="border-b border-zinc-300 text-zinc-600 dark:text-zinc-400 dark:border-zinc-700">
            <th scope="col" className="px-3 py-2 font-medium">
              Period
            </th>
            <th scope="col" className="px-3 py-2 text-right font-medium">
              Value
            </th>
            <th scope="col" className="px-3 py-2 font-medium">
              Release
            </th>
          </tr>
        </thead>
        <tbody>
          {[...rows].reverse().map((row) => (
            <tr key={row.period_start} className="border-b border-zinc-100 dark:border-zinc-900">
              <td className="px-3 py-1.5">{row.period_label}</td>
              <td className="px-3 py-1.5 text-right tabular-nums">
                {row.value === null ? (
                  <span className="text-zinc-600 dark:text-zinc-400">No value</span>
                ) : (
                  formatValue(row.display_value, unit)
                )}
              </td>
              <td className="px-3 py-1.5 text-xs text-zinc-600 dark:text-zinc-400">
                {row.release_tag}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
