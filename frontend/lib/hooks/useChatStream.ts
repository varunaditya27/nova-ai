"use client";

import { useCallback, useRef, useState } from "react";
import { chatStreamRequest, getReady, postChat, type Outgoing } from "@/lib/api/client";
import {
  initialStreamState,
  parseSSE,
  streamReducer,
  type StreamFrame,
  type StreamState,
} from "@/lib/chat/streamReducer";
import { OOPS, whyResting } from "@/lib/voice";

const pause = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

/** The server says how long each word should wait. Nobody waits for a page they are not looking at. */
function wait(frame: StreamFrame): Promise<void> | null {
  if (frame.type !== "token" || frame.data.delay_ms <= 0 || document.hidden) return null;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return null;
  return pause(frame.data.delay_ms);
}

/**
 * One reply at a time. The stream can break (a proxy, a laptop lid) while Nova is still writing; the
 * same message is then asked for again by its id, and she answers with the reply she already wrote.
 */
export function useChatStream() {
  const [state, setState] = useState<StreamState>(initialStreamState);
  const current = useRef<AbortController | null>(null);

  const reset = useCallback(() => setState(initialStreamState), []);

  const fail = useCallback(async () => {
    const ready = await getReady().catch(() => undefined);
    const error = ready?.missing ? `${whyResting(ready)} Your message isn’t lost.` : OOPS.reply;
    const failed: StreamState = { ...initialStreamState, phase: "error", error };
    setState(failed);
    return failed;
  }, []);

  const askAgain = useCallback(
    async (outgoing: Outgoing): Promise<StreamState> => {
      try {
        const r = await postChat(outgoing);
        const next: StreamState = {
          phase: "done",
          text: r.response,
          echoes: r.echoes,
          sessionId: r.session_id,
          meta: r,
        };
        setState(next);
        return next;
      } catch {
        return fail();
      }
    },
    [fail],
  );

  const send = useCallback(
    async (outgoing: Outgoing): Promise<StreamState> => {
      current.current?.abort();
      const controller = new AbortController();
      current.current = controller;
      let local: StreamState = { ...initialStreamState, phase: "streaming" };
      setState(local);
      try {
        const res = await fetch("/api/chat/stream", {
          ...chatStreamRequest(outgoing),
          signal: controller.signal,
        });
        if (!res.ok || !res.body) throw new Error(`stream ${res.status}`);
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        for (;;) {
          const { value, done } = await reader.read();
          if (done) break;
          const parsed = parseSSE(decoder.decode(value, { stream: true }), buffer);
          buffer = parsed.buffer;
          for (const frame of parsed.frames) {
            await wait(frame);
            local = streamReducer(local, frame);
            setState(local);
          }
        }
        if (local.phase === "error") return fail(); // she tried and could not; asking again now won't help
        if (local.phase !== "done") throw new Error("stream ended early");
        return local;
      } catch (err) {
        if ((err as Error).name === "AbortError") return local;
        return askAgain(outgoing);
      }
    },
    [askAgain, fail],
  );

  return { state, send, reset };
}
