"use client";

import { useQuery } from "@tanstack/react-query";
import { getReady } from "@/lib/api/client";
import type { Ready } from "@/lib/api/types";

/** Nova's pulse, polled gently. When she can't answer, `ready` says what is missing. */
export function useAwake(): { awake: boolean; checking: boolean; ready?: Ready } {
  const q = useQuery({
    queryKey: ["ready"],
    queryFn: getReady,
    refetchInterval: 30_000,
    retry: false,
    staleTime: 0,
  });
  return { awake: q.data?.status === "ready", checking: q.isLoading, ready: q.data };
}
