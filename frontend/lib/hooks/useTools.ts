"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  addToolRecord,
  changeToolRecord,
  confirmTool,
  denyTool,
  getPendingTools,
  getToolHistory,
  getToolRecords,
  undoTool,
} from "@/lib/api/client";

/** Pending SOFT/HARD confirmations. Polled, since there is no push channel. */
export function usePendingTools() {
  return useQuery({
    queryKey: ["tools", "pending"],
    queryFn: getPendingTools,
    refetchInterval: 8000,
  });
}

export function useToolHistory() {
  return useQuery({ queryKey: ["tools", "history"], queryFn: getToolHistory });
}

/** Confirm (execute) or deny a pending action; both refresh the pending list + history. */
export function useToolActions() {
  const qc = useQueryClient();
  const invalidate = () => qc.invalidateQueries({ queryKey: ["tools"] });
  const confirm = useMutation({
    mutationFn: confirmTool,
    onSuccess: invalidate,
  });
  const deny = useMutation({ mutationFn: denyTool, onSuccess: invalidate });
  const undo = useMutation({ mutationFn: undoTool, onSuccess: invalidate });
  return { confirm, deny, undo };
}

/** The reminders or notes Nova is holding. */
export function useRecords(kind: "reminders" | "notes") {
  const qc = useQueryClient();
  const onSuccess = () => qc.invalidateQueries({ queryKey: ["tools"] });
  return {
    list: useQuery({ queryKey: ["tools", kind], queryFn: () => getToolRecords(kind) }),
    add: useMutation({ mutationFn: (v: { text: string; due?: string }) => addToolRecord(kind, v.text, v.due), onSuccess }),
    change: useMutation({
      mutationFn: (v: { id: string; operation: "complete" | "delete" }) => changeToolRecord(kind, v.id, v.operation),
      onSuccess,
    }),
  };
}
