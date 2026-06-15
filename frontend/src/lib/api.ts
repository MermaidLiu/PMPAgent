const API_BASE = process.env.NEXT_PUBLIC_API_URL || "";

async function fetchAPI<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      ...(options?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...options?.headers,
    },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "API Error");
  }
  return res.json();
}

export interface Case {
  id: number;
  case_id: string;
  age: number | null;
  gender: string | null;
  grade_label: "high" | "low" | "unknown";
  ca125: number | null;
  cea: number | null;
  ascites: number;
  tumor_size: number | null;
  ki67: number | null;
  notes: string | null;
  dicom_path: string | null;
  dicom_count: number;
  status: string;
  created_at: string;
}

export interface DashboardStats {
  total_cases: number;
  high_grade_count: number;
  low_grade_count: number;
  unknown_count: number;
  predictions_count: number;
  model_trained: boolean;
  latest_accuracy: number | null;
}

export interface Prediction {
  id: number;
  case_id: string;
  predicted_grade: "high" | "low";
  confidence: number;
  high_prob: number;
  low_prob: number;
  agent_report: string | null;
  model_version: string;
  created_at: string;
}

export interface AgentAnalysis {
  case_id: string;
  predicted_grade: "high" | "low";
  confidence: number;
  report: string;
  recommendations: string[];
  risk_factors: string[];
}

export interface ModelMetrics {
  id: number;
  accuracy: number;
  precision_high: number;
  recall_high: number;
  f1_high: number;
  auc: number;
  train_samples: number;
  test_samples: number;
  model_version: string;
  created_at: string;
}

export const api = {
  getStats: () => fetchAPI<DashboardStats>("/api/dashboard/stats"),
  getCases: (grade?: string) =>
    fetchAPI<Case[]>(`/api/cases${grade ? `?grade=${grade}` : ""}`),
  getCase: (id: string) => fetchAPI<Case>(`/api/cases/${id}`),
  createCase: (data: Partial<Case>) =>
    fetchAPI<Case>("/api/cases", { method: "POST", body: JSON.stringify(data) }),
  deleteCase: (id: string) =>
    fetchAPI(`/api/cases/${id}`, { method: "DELETE" }),
  importCSV: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return fetchAPI<{ imported: number; updated: number; errors: string[] }>(
      "/api/cases/import-csv",
      { method: "POST", body: form }
    );
  },
  uploadDicom: (caseId: string, files: FileList) => {
    const form = new FormData();
    Array.from(files).forEach((f) => form.append("files", f));
    return fetchAPI<{ uploaded_files: number }>(`/api/cases/${caseId}/dicom`, {
      method: "POST",
      body: form,
    });
  },
  predict: (caseId: string) =>
    fetchAPI<Prediction>("/api/predict", {
      method: "POST",
      body: JSON.stringify({ case_id: caseId }),
    }),
  getPredictions: () => fetchAPI<Prediction[]>("/api/predictions"),
  agentAnalyze: (caseId: string) =>
    fetchAPI<AgentAnalysis>("/api/agent/analyze", {
      method: "POST",
      body: JSON.stringify({ case_id: caseId, include_dicom_summary: true }),
    }),
  trainModel: () =>
    fetchAPI<ModelMetrics>("/api/model/train", {
      method: "POST",
      body: JSON.stringify({ test_size: 0.2 }),
    }),
  getModelMetrics: () => fetchAPI<ModelMetrics[]>("/api/model/metrics"),
  getModelStatus: () =>
    fetchAPI<{ trained: boolean; version: string | null }>("/api/model/status"),
};

export function gradeLabel(label: string) {
  return label === "high" ? "高级别" : label === "low" ? "低级别" : "未标注";
}

export function gradeBadgeClass(label: string) {
  return label === "high" ? "badge-high" : label === "low" ? "badge-low" : "badge-unknown";
}
