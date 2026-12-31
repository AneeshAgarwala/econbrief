/**
 * The mark and wordmark, for a dark olive surface (Brand.md §7). The mark is an E drawn as a
 * chart: two axes and two series. It repeats src/app/icon.svg.
 */
export function Logo() {
  return (
    <span className="flex items-center gap-2.5">
      <svg viewBox="0 0 32 32" className="size-9" aria-hidden="true">
        <defs>
          <linearGradient id="logo-olive" x1="0" y1="0" x2="1" y2="1">
            <stop stopColor="#8d9c34" />
            <stop offset="1" stopColor="#4a561a" />
          </linearGradient>
        </defs>
        <rect width="32" height="32" rx="8" fill="url(#logo-olive)" />
        <g fill="none" strokeWidth="3.6" strokeLinecap="round" strokeLinejoin="round">
          <path d="M8 13v12h16" stroke="#ffffff" />
          <path d="M8 19c5 0 8-1 11-4" stroke="#ffffff" />
          <path d="M8 13c7 0 11.500-1.500 16-6" stroke="#d9e27a" />
        </g>
      </svg>
      <span className="font-display text-xl font-semibold tracking-tight">
        Econ<span className="text-brand">Brief</span>
      </span>
    </span>
  );
}
