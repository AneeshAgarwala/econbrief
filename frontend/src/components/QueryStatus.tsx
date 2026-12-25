import { ApiError } from "@/lib/api/client";

export function Loading({ label }: { label: string }) {
  return (
    <p role="status" className="text-sm text-zinc-600 dark:text-zinc-400">
      Loading {label}…
    </p>
  );
}

export function ErrorMessage({ error }: { error: unknown }) {
  const message =
    error instanceof ApiError
      ? error.message
      : "Something went wrong while loading this page. Try again.";
  return (
    <p role="alert" className="rounded border border-red-300 bg-red-50 p-3 text-sm text-red-800">
      {message}
    </p>
  );
}
