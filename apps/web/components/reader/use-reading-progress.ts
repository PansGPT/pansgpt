"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { ReaderProgressRequest } from "@pansgpt/types";
import { env } from "@/env";
import { openedSchema } from "@/lib/library-catalog";

export function useReadingProgress(
  documentId: string,
  token: string | undefined,
  initialPage: number,
  active: boolean
) {
  const latest = useRef(initialPage);
  const saved = useRef<number | null>(null);
  const [status, setStatus] = useState<"saved" | "saving" | "pending" | "error">("pending");
  const updatePage = useCallback((page: number) => {
    if (latest.current === page) return;
    latest.current = page;
    setStatus((previous) =>
      previous === "error" ? "error" : saved.current === page ? "saved" : "pending"
    );
  }, []);
  const saveNow = useRef<() => void>(() => undefined);
  const retry = useCallback(() => saveNow.current(), []);
  useEffect(() => {
    if (!token || !active) return;
    let disposed = false;
    let inFlight = false;
    let flushPending = false;
    const url = `${env.NEXT_PUBLIC_API_URL}/api/v1/library/catalog/${documentId}/progress`;
    const request = (page: number): Promise<Response> =>
      fetch(url, {
        method: "PATCH",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify({ page } satisfies ReaderProgressRequest),
        cache: "no-store",
        keepalive: true,
        signal: AbortSignal.timeout(15000),
      });
    async function save(flush = false): Promise<void> {
      if (inFlight) {
        flushPending ||= flush;
        return;
      }
      if (latest.current === saved.current || (disposed && !flush)) return;
      inFlight = true;
      const page = latest.current;
      if (!disposed) setStatus("saving");
      try {
        const response = await request(page);
        if (!response.ok) throw new Error("Progress unavailable");
        const result = openedSchema.parse(await response.json());
        if (result.document_id !== documentId || result.last_page_read !== page)
          throw new Error("Position mismatch");
        saved.current = page;
        if (!disposed) setStatus(latest.current === page ? "saved" : "pending");
      } catch {
        if (!disposed) setStatus("error");
      } finally {
        inFlight = false;
        const needsFlush = flushPending && latest.current !== page;
        flushPending = false;
        if (needsFlush) void save(true);
      }
    }
    function flush(): void {
      // A pagehide flush must not race an older save for this document.
      void save(true);
    }
    function visibility(): void {
      if (document.visibilityState === "hidden") flush();
    }
    saveNow.current = () => {
      void save();
    };
    void save();
    const timer = setInterval(() => {
      void save();
    }, 30000);
    window.addEventListener("pagehide", flush);
    document.addEventListener("visibilitychange", visibility);
    return () => {
      clearInterval(timer);
      disposed = true;
      window.removeEventListener("pagehide", flush);
      document.removeEventListener("visibilitychange", visibility);
      flush();
      saveNow.current = () => undefined;
    };
  }, [documentId, token, active]);
  return { status, updatePage, retry };
}
