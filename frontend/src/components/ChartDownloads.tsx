/** Links to the chart shown as an image, with its title and source line (Spec.md BRIEF-5). */
export function ChartDownloads({
  href,
  part,
}: {
  href: (format: "png" | "svg") => string;
  part?: number;
}) {
  const name = part ? `chart ${part}` : "chart";
  return (
    <p className="flex gap-3 text-sm print:hidden">
      Download {name}:
      {(["png", "svg"] as const).map((format) => (
        <a
          key={format}
          href={href(format)}
          aria-label={`Download ${name} as ${format.toUpperCase()}`}
          className="underline underline-offset-2"
        >
          {format.toUpperCase()}
        </a>
      ))}
    </p>
  );
}
