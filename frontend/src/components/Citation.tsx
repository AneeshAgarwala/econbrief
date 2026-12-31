"use client";

import { useState } from "react";

/** A full reference to a series, with a button to copy it (Brand.md §3.4). */
export function Citation({ text }: { text: string }) {
  const [status, setStatus] = useState("");

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setStatus("Copied");
    } catch {
      setStatus("Could not copy. Select the text instead.");
    }
  }

  return (
    <details className="text-sm">
      <summary className="cursor-pointer font-medium">Cite this series</summary>
      <p className="mt-2 break-words rounded border border-line bg-paper p-3">{text}</p>
      <div className="mt-2 flex items-center gap-3">
        <button
          type="button"
          onClick={() => void copy()}
          className="rounded border border-line bg-paper px-3 py-1.5 font-medium hover:border-brand hover:text-brand"
        >
          Copy citation
        </button>
        <span role="status">{status}</span>
      </div>
    </details>
  );
}
