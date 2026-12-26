"use client";

import { useCallback, useEffect, useState } from "react";

const KEY = "nova-draft";

/** What you were writing, still there after a look at another page. It goes when the tab does. */
export function useDraft() {
  const [value, setValue] = useState("");
  useEffect(() => {
    try {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- one-time client-only read
      setValue(sessionStorage.getItem(KEY) ?? "");
    } catch {
      /* private mode */
    }
  }, []);
  const write = useCallback((text: string) => {
    setValue(text);
    try {
      sessionStorage.setItem(KEY, text);
    } catch {
      /* private mode */
    }
  }, []);
  return [value, write] as const;
}
