export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col justify-center gap-4 px-6 py-24">
      <h1 className="text-4xl font-semibold tracking-tight">EconBrief</h1>
      <p className="text-lg text-zinc-600 dark:text-zinc-400">
        From economic data to research insight.
      </p>
      <p className="text-sm text-zinc-500">
        Pilot in development. Australian economic indicators from the ABS and RBA.
      </p>
    </main>
  );
}
