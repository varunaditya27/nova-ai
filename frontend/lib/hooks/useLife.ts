"use client";

import { useQuery } from "@tanstack/react-query";
import {
  getCalendar,
  getChapters,
  getLookBacks,
  getMuseum,
  getSummaries,
} from "@/lib/api/client";

/** The weeks (Layer 10 longitudinal summaries), newest first. */
export function useSummaries() {
  return useQuery({ queryKey: ["summaries"], queryFn: () => getSummaries(12) });
}

export function useChapters() {
  return useQuery({ queryKey: ["chapters"], queryFn: getChapters });
}

export function useLookBacks() {
  return useQuery({ queryKey: ["look-backs"], queryFn: getLookBacks });
}

export function useCalendar(start?: string, end?: string) {
  return useQuery({
    queryKey: ["calendar", start, end],
    queryFn: () => getCalendar(start, end),
  });
}

export function useMuseum() {
  return useQuery({ queryKey: ["museum"], queryFn: getMuseum });
}
