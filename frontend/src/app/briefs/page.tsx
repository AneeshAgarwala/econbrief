import type { Metadata } from "next";

import { BriefList } from "@/components/BriefList";

export const metadata: Metadata = { title: "Briefs" };

export default function BriefsPage() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-4 px-6 py-12">
      <h1 className="text-2xl font-semibold tracking-tight">Briefs</h1>
      <p className="text-sm text-zinc-600 dark:text-zinc-400">
        Saved in the EconBrief database on this computer.
      </p>
      <BriefList />
    </main>
  );
}
