/** Line drawings in the manner of the logo, by theme ID. */
const DRAWINGS: Record<string, string> = {
  // A shopping basket
  inflation: "M3 10h18l-2 10H5L3 10zM8 10l3-6M16 10l-3-6M9.500 14v2.500M14.500 14v2.500",
  // Two people
  labour:
    "M9 11a3.500 3.500 0 1 0 0-7 3.500 3.500 0 0 0 0 7zM2.500 20c0-4 2.500-6 6.500-6s6.500 2 6.500 6M16 4.500a3.500 3.500 0 0 1 0 6M18 14.500c2.300.8 3.500 2.700 3.500 5.500",
  // Layers
  growth: "M12 3l9 4.500-9 4.500-9-4.500L12 3zM3 12l9 4.500 9-4.500M3 16.500L12 21l9-4.500",
  // A per cent sign
  rates:
    "M19 5L5 19M7 9.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5zM17 19.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5z",
};

/** Decorative: the theme's name is always shown beside it. */
export function ThemeIcon({ themeId, className = "" }: { themeId: string; className?: string }) {
  const drawing = DRAWINGS[themeId];
  if (!drawing) return null;
  return (
    <svg
      viewBox="0 0 24 24"
      className={`shrink-0 fill-none stroke-current ${className}`}
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={drawing} />
    </svg>
  );
}
