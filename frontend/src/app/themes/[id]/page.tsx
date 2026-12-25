import type { Metadata } from "next";
import { Suspense } from "react";

import { Loading } from "@/components/QueryStatus";
import { ThemeView } from "@/components/ThemeView";

export const metadata: Metadata = { title: "Theme" };

export default function ThemePage({ params }: PageProps<"/themes/[id]">) {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-4 px-6 py-12">
      <Suspense fallback={<Loading label="theme" />}>
        {params.then(({ id }) => (
          <ThemeView themeId={id} />
        ))}
      </Suspense>
    </main>
  );
}
