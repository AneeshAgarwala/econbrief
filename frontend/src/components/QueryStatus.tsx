import { ApiError } from "@/lib/api/client";

export function Loading({ label }: { label: string }) {
  return (
    <p role="status" className="text-sm text-muted">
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
    <p role="alert" className="border-l-2 border-red-700 pl-3 text-sm text-red-700">
      {message}
    </p>
  );
}
