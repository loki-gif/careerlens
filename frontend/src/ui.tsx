import { useEffect, useRef, useState, type ReactNode } from "react";
import * as D from "@radix-ui/react-dialog";
import { X, LoaderCircle } from "lucide-react";
import { Problem } from "./api";
export function Dialog({
  title,
  children,
  close,
}: {
  title: string;
  children: ReactNode;
  close: () => void;
}) {
  const [previous] = useState(
    () => document.activeElement as HTMLElement | null,
  );
  return (
    <D.Root open onOpenChange={(v) => !v && close()}>
      <D.Portal>
        <D.Overlay className="overlay" />
        <D.Content
          className="modal panel"
          aria-describedby={undefined}
          onCloseAutoFocus={(e) => {
            e.preventDefault();
            previous?.focus();
          }}
        >
          <div className="row">
            <D.Title>{title}</D.Title>
            <D.Close className="icon" aria-label="Close">
              <X />
            </D.Close>
          </div>
          {children}
        </D.Content>
      </D.Portal>
    </D.Root>
  );
}
export const pretty = (v?: string | null) =>
  v
    ?.replaceAll("_", " ")
    .toLowerCase()
    .replace(/^./, (s) => s.toUpperCase()) || "Unknown";
export const pct = (n?: number | null, digits = 2) =>
  n == null
    ? "Not assessable"
    : new Intl.NumberFormat("en", {
        style: "percent",
        maximumFractionDigits: digits,
      }).format(n);
export function Message({ error }: { error: unknown }) {
  return error ? (
    <p role="alert" className="notice">
      {error instanceof Problem
        ? error.message
        : "Unexpected response. Check the backend."}
    </p>
  ) : null;
}
export function Check({
  value,
  set,
  children,
}: {
  value: boolean;
  set: (b: boolean) => void;
  children: ReactNode;
}) {
  return (
    <label className="flex gap-3 items-start my-4">
      <input
        type="checkbox"
        checked={value}
        onChange={(e) => set(e.target.checked)}
      />
      {children}
    </label>
  );
}
export function useTask(scope = "") {
  const current = useRef<AbortController | null>(null);
  const [busy, setBusy] = useState(false),
    [error, setError] = useState<unknown>();
  useEffect(() => {
    setError(null);
    setBusy(false);
    return () => {
      current.current?.abort();
      current.current = null;
    };
  }, [scope]);
  function cancel() {
    current.current?.abort();
    current.current = null;
    setBusy(false);
  }
  async function run<T>(
    task: (s: AbortSignal) => Promise<T>,
    done: (data: T) => void,
    failed?: (e: unknown) => void,
  ) {
    if (current.current) return;
    const c = (current.current = new AbortController());
    setBusy(true);
    setError(null);
    try {
      const data = await task(c.signal);
      if (!c.signal.aborted) done(data);
    } catch (e) {
      if (!c.signal.aborted) {
        setError(e);
        failed?.(e);
      }
    } finally {
      if (current.current === c) cancel();
    }
  }
  return { busy, run, cancel, error };
}
export function Waiting({
  external,
  cancel,
}: {
  external: boolean;
  cancel: () => void;
}) {
  const [time, set] = useState(0);
  useEffect(() => {
    const start = Date.now(),
      timer = setInterval(
        () => set(Math.floor((Date.now() - start) / 1000)),
        1000,
      );
    return () => clearInterval(timer);
  }, []);
  return (
    <div className="panel text-center">
      <LoaderCircle className="mx-auto animate-spin" size={36} />
      <h2 role="status">Processing request</h2>
      <strong>{time}s elapsed</strong>
      <p>
        CareerLens reads the documents, finds requirements and compares resume evidence.
        The first analysis can take a minute or longer while the local model
        loads.
      </p>
      <p>
        {external
          ? "External processing authorized for this request."
          : "Local processing only."}
      </p>
      <button onClick={cancel}>Stop waiting</button>
      <p>Server processing may continue after you leave.</p>
    </div>
  );
}
