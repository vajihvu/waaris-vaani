/**
 * TanStack Query hooks wrapping the typed API client.
 */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  api,
  type SpeakerRelation,
  type TranscriptSource,
} from "../api/client";

export function useConfig() {
  return useQuery({
    queryKey: ["config"],
    queryFn: api.getConfig,
    staleTime: 5 * 60_000,
  });
}

export function useCase(id: string | undefined) {
  return useQuery({
    queryKey: ["case", id],
    queryFn: () => api.getCase(id!),
    enabled: Boolean(id),
  });
}

export function useCreateCase() {
  return useMutation({
    mutationFn: (body: {
      speaker_relation: SpeakerRelation;
      deceased_name: string;
      consent_given: true;
    }) => api.createCase(body),
  });
}

export function usePostTranscript(caseId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: {
      text: string;
      source: TranscriptSource;
      stt_confidence?: number;
    }) => api.postTranscript(caseId, body),
    onSuccess: (data) => {
      qc.setQueryData(["case", caseId], data);
    },
  });
}

export function usePostCorrection(caseId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: {
      text: string;
      source: TranscriptSource;
      expected_version: number;
    }) => api.postCorrection(caseId, body),
    onSuccess: (data) => {
      qc.setQueryData(["case", caseId], data);
    },
    onError: () => {
      // Refetch latest state on 409 CONFLICT
      qc.invalidateQueries({ queryKey: ["case", caseId] });
    },
  });
}

export function usePostAnswer(caseId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: {
      question_id: string;
      answer: string;
      source: TranscriptSource;
    }) => api.postAnswer(caseId, body),
    onSuccess: (data) => {
      qc.setQueryData(["case", caseId], data);
    },
  });
}

export function usePostUndo(caseId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => api.postUndo(caseId),
    onSuccess: (data) => {
      qc.setQueryData(["case", caseId], data);
    },
  });
}

export function useConfirmCase(caseId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { operator_ack_flagged: boolean }) =>
      api.confirmCase(caseId, body),
    onSuccess: (data) => {
      qc.setQueryData(["case", caseId], data);
    },
  });
}

export function useDeleteCase() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (caseId: string) => api.deleteCase(caseId),
    onSuccess: (_data, caseId) => {
      qc.removeQueries({ queryKey: ["case", caseId] });
      localStorage.removeItem("waaris_case_id");
    },
  });
}

export function useHeirs(caseId: string | undefined) {
  return useQuery({
    queryKey: ["heirs", caseId],
    queryFn: () => api.getHeirs(caseId!),
    enabled: Boolean(caseId),
  });
}

export function useChecklist(caseId: string | undefined) {
  return useQuery({
    queryKey: ["checklist", caseId],
    queryFn: () => api.getChecklist(caseId!),
    enabled: Boolean(caseId),
  });
}

export function useAffidavit(caseId: string | undefined) {
  return useQuery({
    queryKey: ["affidavit", caseId],
    queryFn: () => api.getAffidavit(caseId!, "json"),
    enabled: Boolean(caseId),
  });
}
