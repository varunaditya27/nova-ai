"use client";

import { useCallback } from "react";
import { useHome } from "@/lib/hooks/useHome";
import { toYou } from "@/lib/voice";

/** Nova's notes say "they" or your name. This turns one into something said to you. */
export function useToYou() {
  const name = useHome().data?.name ?? "";
  return useCallback((note: string) => toYou(note, name), [name]);
}
