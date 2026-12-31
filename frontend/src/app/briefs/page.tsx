import type { Metadata } from "next";

import { BriefList } from "@/components/BriefList";

export const metadata: Metadata = { title: "Briefs" };

export default function BriefsPage() {
  return (
    <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-6 py-10">
      <h1 className="font-display text-3xl font-semibold tracking-tight">Briefs</h1>
      <p className="text-sm text-muted">Saved in the EconBrief database on this computer.</p>
      <BriefList />
    </main>
  );
}
