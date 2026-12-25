"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  correctMemory,
  deleteMemory,
  forgetMessage,
  getBookmarks,
  getIntegrity,
  getMemory,
  getMemoryAudit,
  getMilestones,
  getSyncStatus,
  removeBookmark,
  removeMilestone,
  setBookmark,
  setMilestone,
} from "@/lib/api/client";

export function useMemoryAudit() {
  return useQuery({ queryKey: ["memory-audit"], queryFn: getMemoryAudit });
}

export function useIntegrity() {
  return useQuery({ queryKey: ["integrity"], queryFn: getIntegrity });
}

export function useSyncStatus() {
  return useQuery({ queryKey: ["sync-status"], queryFn: getSyncStatus });
}

export function useDeleteMemory() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (v: { id: string; andMessages: boolean }) => deleteMemory(v.id, v.andMessages),
    // Not "memory": the sheet showing the receipt still holds this one's (now missing) detail query.
    onSuccess: () => {
      for (const key of ["memory-audit", "integrity", "messages", "knowledge", "chapters", "look-backs"])
        qc.invalidateQueries({ queryKey: [key] });
    },
  });
}

export function useCorrectMemory() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (v: { id: string; correction: Parameters<typeof correctMemory>[1] }) =>
      correctMemory(v.id, v.correction),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["memory-audit"] });
      qc.invalidateQueries({ queryKey: ["memory"] });
    },
  });
}

/** Forget one exchange, and everything Nova took from it. */
export function useForgetMessage() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: forgetMessage, onSuccess: () => qc.invalidateQueries() });
}

export function useBookmarks(category?: string) {
  return useQuery({
    queryKey: ["bookmarks", category ?? "all"],
    queryFn: () => getBookmarks(category),
  });
}

export function useMilestones() {
  return useQuery({ queryKey: ["milestones"], queryFn: getMilestones });
}

/** Toggle a message's bookmark/milestone flag; refreshes the thread + the relevant lens list. */
export function useAnnotate() {
  const qc = useQueryClient();
  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ["messages"] });
    qc.invalidateQueries({ queryKey: ["bookmarks"] });
    qc.invalidateQueries({ queryKey: ["milestones"] });
  };
  const bookmark = useMutation({
    mutationFn: (v: { id: string; on: boolean; category?: string }) =>
      v.on ? setBookmark(v.id, v.category) : removeBookmark(v.id),
    onSuccess: invalidate,
  });
  const milestone = useMutation({
    mutationFn: (v: { id: string; on: boolean; label?: string }) =>
      v.on ? setMilestone(v.id, v.label) : removeMilestone(v.id),
    onSuccess: invalidate,
  });
  return { bookmark, milestone };
}

/** One memory in full, fetched when its detail sheet opens. */
export function useMemoryDetail(id: string | null) {
  return useQuery({
    queryKey: ["memory", id],
    queryFn: () => getMemory(id as string),
    enabled: Boolean(id),
  });
}
