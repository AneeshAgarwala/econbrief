/** Links to the chart shown as an image, with its title and source line (Spec.md BRIEF-5). */
export function ChartDownloads({ href }: { href: (format: "png" | "svg") => string }) {
  return (
    <p className="flex gap-3 text-sm print:hidden">
      Download chart:
      {(["png", "svg"] as const).map((format) => (
        <a
          key={format}
          href={href(format)}
          aria-label={`Download chart as ${format.toUpperCase()}`}
          className="underline underline-offset-2"
        >
          {format.toUpperCase()}
        </a>
      ))}
    </p>
  );
}
