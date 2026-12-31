export function SiteFooter() {
  return (
    <footer className="on-olive mt-auto text-muted print:hidden">
      <div className="mx-auto flex w-full max-w-6xl flex-col gap-1 px-6 py-6 text-xs">
        <p>
          Data from the Australian Bureau of Statistics (ABS) and the Reserve Bank of Australia
          (RBA), used under CC BY 4.0. Neither endorses EconBrief.
        </p>
        <p>Open an indicator to see its source, series IDs, retrieval date and limitations.</p>
      </div>
    </footer>
  );
}
