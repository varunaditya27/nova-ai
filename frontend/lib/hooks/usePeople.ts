"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { editPerson, forgetPerson, getPeople, getPerson } from "@/lib/api/client";

export function usePeople() {
  return useQuery({ queryKey: ["people"], queryFn: getPeople });
}

export function usePerson(personId: string) {
  return useQuery({
    queryKey: ["people", personId],
    queryFn: () => getPerson(personId),
    enabled: Boolean(personId),
  });
}

export function useEditPerson() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (v: { id: string; patch: Parameters<typeof editPerson>[1] }) => editPerson(v.id, v.patch),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["people"] }),
  });
}

export function useForgetPerson() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (v: { id: string; andMessages: boolean }) => forgetPerson(v.id, v.andMessages),
    // Their own page is still showing the receipt, so only the list and what else changed refetches.
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["people"], exact: true });
      for (const key of ["messages", "memory-audit", "knowledge"]) qc.invalidateQueries({ queryKey: [key] });
    },
  });
}
