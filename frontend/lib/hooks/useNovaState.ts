"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createGoal,
  deleteGoal,
  getGoal,
  getGoals,
  getOnboarding,
  getNovaFirst,
  getRelationship,
  getSessions,
  putSittingNote,
  reachMilestone,
  updateGoal,
} from "@/lib/api/client";

export function useGoals(status?: string) {
  return useQuery({
    queryKey: ["goals", status ?? "active"],
    queryFn: () => getGoals(status),
  });
}

export function useCreateGoal() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (vars: { title: string; description?: string }) =>
      createGoal(vars.title, vars.description),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["goals"] }),
  });
}

export function useUpdateGoal() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (v: {
      id: string;
      patch: { status?: string; progress_score?: number };
    }) => updateGoal(v.id, v.patch),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["goals"] });
      qc.invalidateQueries({ queryKey: ["goal"] });
      qc.invalidateQueries({ queryKey: ["home"] });
    },
  });
}

export function useDeleteGoal() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => deleteGoal(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["goals"] }),
  });
}

export function useRelationship() {
  return useQuery({ queryKey: ["relationship"], queryFn: getRelationship });
}

export function useWaitingForYou() {
  return useQuery({ queryKey: ["nova-first"], queryFn: getNovaFirst });
}

export function useReachMilestone() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (v: { goalId: string; milestoneId: string }) => reachMilestone(v.goalId, v.milestoneId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["goals"] });
      qc.invalidateQueries({ queryKey: ["goal"] });
    },
  });
}

export function useOnboarding() {
  return useQuery({ queryKey: ["onboarding"], queryFn: getOnboarding });
}

/** Put right what Nova noted about a conversation. */
export function useSittingNote() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (v: { key: string; note: string }) => putSittingNote(v.key, v.note),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["sessions"] }),
  });
}

export function useSessions() {
  return useQuery({ queryKey: ["sessions"], queryFn: getSessions });
}

export function useGoal(id: string) {
  return useQuery({
    queryKey: ["goal", id],
    queryFn: () => getGoal(id),
    enabled: Boolean(id),
  });
}
