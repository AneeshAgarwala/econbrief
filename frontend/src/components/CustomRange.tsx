"use client";

import { monthToDate } from "@/lib/ranges";

type Props = {
  from: string;
  to: string;
  onChange: (change: { from?: string; to?: string }) => void;
};

/**
 * First and last month of a custom range. Browsers without a month picker show a text box,
 * so an entry that is not a month is reported rather than silently ignored.
 */
export function CustomRange({ from, to, onChange }: Props) {
  const invalid = [from, to].some((m) => m !== "" && monthToDate(m) === null);
  return (
    <div className="flex flex-col gap-1">
      <div className="flex gap-2">
        <MonthInput label="From" value={from} onChange={(v) => onChange({ from: v })} />
        <MonthInput label="To" value={to} onChange={(v) => onChange({ to: v })} />
      </div>
      {invalid && (
        <p role="alert" className="text-red-700 dark:text-red-300">
          Enter each month as YYYY-MM, e.g. 2020-03. Until then, that end of the range is open.
        </p>
      )}
    </div>
  );
}

function MonthInput({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="flex flex-col gap-1">
      <span className="text-zinc-600 dark:text-zinc-400">{label}</span>
      <input
        type="month"
        placeholder="YYYY-MM"
        value={value}
        aria-invalid={value !== "" && monthToDate(value) === null}
        onChange={(e) => onChange(e.target.value)}
        className="rounded border border-zinc-300 px-2 py-1 aria-invalid:border-red-700 dark:border-zinc-700 dark:bg-zinc-900"
      />
    </label>
  );
}
