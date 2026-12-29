"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  addFact,
  editFact,
  endSituation,
  forgetFact,
  forgetHelps,
  forgetSituation,
  forgetUpset,
  getKnowledge,
  setName,
} from "@/lib/api/client";

export function useKnowledge() {
  return useQuery({ queryKey: ["knowledge"], queryFn: getKnowledge });
}

/** Every way to put right what Nova knows. */
export function useCorrections() {
  const qc = useQueryClient();
  const onSuccess = () => {
    for (const key of ["knowledge", "home", "messages", "memory-audit"])
      qc.invalidateQueries({ queryKey: [key] });
  };
  return {
    name: useMutation({ mutationFn: setName, onSuccess }),
    add: useMutation({ mutationFn: addFact, onSuccess }),
    edit: useMutation({ mutationFn: (v: { id: string; text: string }) => editFact(v.id, v.text), onSuccess }),
    forget: useMutation({ mutationFn: forgetFact, onSuccess }),
    over: useMutation({ mutationFn: endSituation, onSuccess }),
    forgetOngoing: useMutation({ mutationFn: forgetSituation, onSuccess }),
    forgetUpset: useMutation({ mutationFn: forgetUpset, onSuccess }),
    forgetHelps: useMutation({ mutationFn: forgetHelps, onSuccess }),
  };
}
