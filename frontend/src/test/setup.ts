import "@testing-library/jest-dom/vitest";

import { useSyncExternalStore } from "react";

// jsdom has no media queries. Tests that need a narrow screen replace this.
Object.defineProperty(window, "matchMedia", {
  configurable: true,
  writable: true,
  value: () => ({ matches: false, addEventListener: () => {}, removeEventListener: () => {} }),
});

// Next.js keeps these hooks in step with window.history; do the same here.
const listeners = new Set<() => void>();
const replaceState = window.history.replaceState.bind(window.history);
window.history.replaceState = (...args) => {
  replaceState(...args);
  listeners.forEach((notify) => notify());
};

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: (url: string) => window.history.replaceState(null, "", url),
  }),
  usePathname: () => window.location.pathname,
  useSearchParams: () =>
    new URLSearchParams(
      useSyncExternalStore(
        (notify) => {
          listeners.add(notify);
          return () => listeners.delete(notify);
        },
        () => window.location.search,
      ),
    ),
}));

afterEach(() => window.history.replaceState(null, "", "/"));
