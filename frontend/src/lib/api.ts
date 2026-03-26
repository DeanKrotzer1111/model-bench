import type {
  ComparisonOut,
  Dataset,
  DatasetVersion,
  DataPoint,
  EvalConfig,
  EvalRun,
  EvalRunDetail,
  RegressionAlert,
  ScoreHistoryEntry,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API error ${res.status}: ${body}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

// ---------------------------------------------------------------------------
// Datasets
// ---------------------------------------------------------------------------

export const datasets = {
  list: () => request<Dataset[]>("/api/datasets"),

  get: (id: string) => request<Dataset>(`/api/datasets/${id}`),

  create: (data: { name: string; description?: string }) =>
    request<Dataset>("/api/datasets", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  update: (id: string, data: { name?: string; description?: string }) =>
    request<Dataset>(`/api/datasets/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    request<void>(`/api/datasets/${id}`, { method: "DELETE" }),

  createVersion: (datasetId: string, data?: { description?: string }) =>
    request<DatasetVersion>(`/api/datasets/${datasetId}/versions`, {
      method: "POST",
      body: JSON.stringify(data ?? {}),
    }),

  getVersion: (datasetId: string, version: number) =>
    request<DatasetVersion>(`/api/datasets/${datasetId}/versions/${version}`),

  listDatapoints: (datasetId: string, version: number) =>
    request<DataPoint[]>(
      `/api/datasets/${datasetId}/versions/${version}/datapoints`
    ),

  addDatapoints: (
    datasetId: string,
    version: number,
    datapoints: { input: string; expected_output?: string }[]
  ) =>
    request<DataPoint[]>(
      `/api/datasets/${datasetId}/versions/${version}/datapoints`,
      { method: "POST", body: JSON.stringify(datapoints) }
    ),

  uploadFile: async (
    datasetId: string,
    version: number,
    file: File
  ): Promise<{ uploaded: number }> => {
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(
      `${API_BASE}/api/datasets/${datasetId}/versions/${version}/upload`,
      { method: "POST", body: form }
    );
    if (!res.ok) throw new Error(`Upload failed: ${res.status}`);
    return res.json();
  },

  split: (
    datasetId: string,
    version: number,
    trainRatio: number = 0.8
  ) =>
    request<{ status: string }>(
      `/api/datasets/${datasetId}/versions/${version}/split?train_ratio=${trainRatio}`,
      { method: "POST" }
    ),
};

// ---------------------------------------------------------------------------
// Evals
// ---------------------------------------------------------------------------

export const evals = {
  listScorers: () => request<string[]>("/api/evals/scorers"),

  start: (config: EvalConfig) =>
    request<EvalRun>("/api/evals", {
      method: "POST",
      body: JSON.stringify(config),
    }),

  list: (params?: { dataset_id?: string; limit?: number; offset?: number }) => {
    const qs = new URLSearchParams();
    if (params?.dataset_id) qs.set("dataset_id", params.dataset_id);
    if (params?.limit) qs.set("limit", String(params.limit));
    if (params?.offset) qs.set("offset", String(params.offset));
    const suffix = qs.toString() ? `?${qs}` : "";
    return request<EvalRun[]>(`/api/evals${suffix}`);
  },

  get: (runId: string) => request<EvalRunDetail>(`/api/evals/${runId}`),
};

// ---------------------------------------------------------------------------
// Results
// ---------------------------------------------------------------------------

export const results = {
  compare: (runIds: string[]) =>
    request<ComparisonOut>("/api/results/compare", {
      method: "POST",
      body: JSON.stringify({ run_ids: runIds }),
    }),

  regression: (runId: string, threshold?: number) => {
    const qs = threshold != null ? `?threshold=${threshold}` : "";
    return request<RegressionAlert[]>(
      `/api/results/${runId}/regression${qs}`
    );
  },

  history: (runId: string, limit?: number) => {
    const qs = limit ? `?limit=${limit}` : "";
    return request<ScoreHistoryEntry[]>(
      `/api/results/${runId}/history${qs}`
    );
  },
};
