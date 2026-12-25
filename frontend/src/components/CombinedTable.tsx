import type { CombinedTable as Table } from "@/lib/api/client";
import { frequencyLabel } from "@/lib/format";

/** Series of one frequency side by side, newest first (Spec.md COMP-7). */
export function CombinedTable({ table, scroll = true }: { table: Table; scroll?: boolean }) {
  const { columns, rows, frequency, total_periods: total } = table;
  const labels = columns.map((c) => c.label).join(", ");
  const caption =
    `${labels}, ${frequencyLabel(frequency)}: ` +
    (rows.length < total
      ? `latest ${rows.length} of ${total} periods`
      : `${total} ${total === 1 ? "period" : "periods"}`);
  const content = (
    <table className="w-full border-collapse text-left text-sm">
      <caption className="mb-2 text-left text-zinc-600 dark:text-zinc-400">{caption}</caption>
      <thead className={scroll ? "sticky top-0 bg-white dark:bg-zinc-950" : undefined}>
        <tr className="border-b border-zinc-300 align-bottom dark:border-zinc-700">
          <th scope="col" className="py-2 pr-4 font-medium">
            Period
          </th>
          {columns.map((c) => (
            <th key={c.label} scope="col" title={c.subtitle} className="px-3 py-2 text-right">
              <span className="font-medium">{c.label}</span>
              <span className="block font-normal text-zinc-600 dark:text-zinc-400">{c.unit}</span>
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.period_start} className="border-b border-zinc-200 dark:border-zinc-800">
            <th scope="row" className="py-1.5 pr-4 font-normal whitespace-nowrap">
              {r.period_label}
            </th>
            {r.values.map((value, i) => (
              <td key={columns[i]?.label} className="px-3 py-1.5 text-right tabular-nums">
                {value ?? <span className="text-zinc-600 dark:text-zinc-400">No value</span>}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
  if (!scroll) return <div className="overflow-x-auto">{content}</div>;
  return (
    // Focusable, so that it can be scrolled with the keyboard.
    <div
      role="region"
      aria-label={`${labels}: table`}
      tabIndex={0}
      className="max-h-[32rem] overflow-auto rounded border border-zinc-200 px-3 pt-2 dark:border-zinc-800"
    >
      {content}
    </div>
  );
}
