import type {
  AnalysisResponse,
  BiasListResponse,
  DatasetValidationResponse,
  EvaluationResponse,
  HealthResponse,
  ModelStatus,
  PaginatedAnalyses,
  StoredAnalysis,
  TrainResponse,
} from "./types";

const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ||
  "/api";

interface ErrorPayload {
  detail?: string | { msg?: string }[];
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...init?.headers,
    },
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status}).`;
    try {
      const payload = (await response.json()) as ErrorPayload;
      if (typeof payload.detail === "string") {
        detail = payload.detail;
      } else if (Array.isArray(payload.detail)) {
        detail = payload.detail.map((item) => item.msg).filter(Boolean).join(" ");
      }
    } catch {
      // Keep the status-based message.
    }
    throw new Error(detail);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export interface AnalysisInput {
  scenario: string;
  reasoning: string;
  alternatives?: string;
  criteria?: string;
}

export interface HistoryQuery {
  page?: number;
  pageSize?: number;
  q?: string;
  label?: string;
}

export const api = {
  health: () => request<HealthResponse>("/health"),

  getBiases: () => request<BiasListResponse>("/biases"),

  getModelStatus: () => request<ModelStatus>("/model/status"),

  getEvaluation: () => request<EvaluationResponse>("/evaluation"),

  analyze: (input: AnalysisInput) =>
    request<AnalysisResponse>("/analyze", {
      method: "POST",
      body: JSON.stringify(input),
    }),

  getAnalyses: (query: HistoryQuery = {}) => {
    const params = new URLSearchParams();
    params.set("page", String(query.page ?? 1));
    params.set("page_size", String(query.pageSize ?? 10));
    if (query.q?.trim()) params.set("q", query.q.trim());
    if (query.label) params.set("label", query.label);
    return request<PaginatedAnalyses>(`/analyses?${params.toString()}`);
  },

  getAnalysis: (id: string) =>
    request<StoredAnalysis>(`/analyses/${encodeURIComponent(id)}`),

  deleteAnalysis: (id: string) =>
    request<void>(`/analyses/${encodeURIComponent(id)}`, { method: "DELETE" }),

  validateDataset: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<DatasetValidationResponse>("/dataset/validate", {
      method: "POST",
      body: form,
    });
  },

  trainModel: (source: "development" | "upload", uploadToken?: string) =>
    request<TrainResponse>("/model/train", {
      method: "POST",
      body: JSON.stringify({
        source,
        upload_token: uploadToken ?? null,
      }),
    }),
};

export function errorMessage(error: unknown): string {
  if (error instanceof Error) return error.message;
  return "Something went wrong. Please try again.";
}
