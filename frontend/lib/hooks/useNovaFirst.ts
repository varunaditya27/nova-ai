"use client";

import { useEffect, useRef } from "react";
import { useQueryClient } from "@tanstack/react-query";
import type { NovaFirst } from "@/lib/api/types";

/** Shows a system notification if you allowed them and are not already looking at Nova. */
function notify(text: string) {
  if (!("Notification" in window) || Notification.permission !== "granted") return;
  if (!document.hidden) return;
  const shown = new Notification("Nova", { body: text, tag: "nova-first" });
  shown.onclick = () => {
    window.focus();
    shown.close();
  };
}

/**
 * Listens for messages Nova writes without being asked: a reminder, a "how did it go?". They are
 * already part of the conversation; this only refreshes it, and marks the tab until you look.
 * EventSource reconnects by itself.
 */
export function useNovaFirst() {
  const qc = useQueryClient();
  const title = useRef<string | null>(null);

  useEffect(() => {
    const source = new EventSource("/api/proactive/stream");
    const look = () => {
      if (document.hidden || title.current === null) return;
      document.title = title.current;
      title.current = null;
    };
    source.addEventListener("message", (event) => {
      const item = JSON.parse((event as MessageEvent).data) as NovaFirst;
      qc.invalidateQueries({ queryKey: ["messages"] });
      qc.invalidateQueries({ queryKey: ["nova-first"] });
      qc.invalidateQueries({ queryKey: ["home"] });
      qc.invalidateQueries({ queryKey: ["tools"] });
      if (document.hidden && title.current === null) {
        title.current = document.title;
        document.title = "• Nova wrote to you";
      }
      notify(item.message);
    });
    // Messages sent while the connection was down are in the thread; fetch it on every reconnect.
    source.addEventListener("open", () => qc.invalidateQueries({ queryKey: ["messages"] }));
    document.addEventListener("visibilitychange", look);
    return () => {
      source.close();
      document.removeEventListener("visibilitychange", look);
    };
  }, [qc]);
}
