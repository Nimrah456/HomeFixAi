import type {
  AuthUser,
  BenchmarkReport,
  DispatchTicket,
  DocumentChunk,
  FleetAnalytics,
  GraphPayload,
  HealthStatus,
  ManualDocument,
  TicketDetailResponse,
} from "./types";

export const API_URL = (
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
).replace(/\/$/, "");

function authHeaders(): HeadersInit {
  if (typeof window === "undefined") return {};
  const token = window.localStorage.getItem("fieldpulse_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }));
    throw new Error(err.detail || `Request failed (${res.status})`);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  health: () => requestJson<HealthStatus>("/health"),
  fleetAnalytics: () => requestJson<FleetAnalytics>("/api/v1/analytics/fleet"),
  latestBenchmark: () => requestJson<BenchmarkReport>("/api/v1/evaluation/latest"),
  runBenchmark: () => requestJson<BenchmarkReport>("/api/v1/evaluation/run", { method: "POST" }),

  listTickets: (params?: { category?: string; status?: string; q?: string }) => {
    const sp = new URLSearchParams();
    if (params?.category && params.category !== "All") sp.set("category", params.category);
    if (params?.status && params.status !== "All") sp.set("status", params.status);
    if (params?.q) sp.set("q", params.q);
    const qs = sp.toString();
    return requestJson<DispatchTicket[]>(`/api/v1/tickets${qs ? `?${qs}` : ""}`);
  },
  createTicket: (payload: {
    title: string;
    appliance_category: string;
    brand: string;
    model_number: string;
    initial_symptom: string;
  }) => requestJson<TicketDetailResponse>("/api/v1/tickets", { method: "POST", body: JSON.stringify(payload) }),
  getTicket: (id: string) => requestJson<TicketDetailResponse>(`/api/v1/tickets/${id}`),
  diagnoseTurn: (
    id: string,
    payload: {
      message: string;
      retrieval_mode?: string;
      appliance_category?: string;
      brand?: string;
      model_number?: string;
      image_analysis_context?: string;
    }
  ) =>
    requestJson<TicketDetailResponse>(`/api/v1/tickets/${id}/diagnose`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateTicketStatus: (id: string, status: string) =>
    requestJson<DispatchTicket>(`/api/v1/tickets/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),
  deleteTicket: (id: string) => requestJson<void>(`/api/v1/tickets/${id}`, { method: "DELETE" }),
  ticketGraph: (id: string) => requestJson<GraphPayload>(`/api/v1/tickets/${id}/graph`),

  listManuals: (category?: string) => {
    const qs = category && category !== "All" ? `?category=${encodeURIComponent(category)}` : "";
    return requestJson<ManualDocument[]>(`/api/v1/manuals${qs}`);
  },
  getManualChunks: (docId: string) =>
    requestJson<{ document: ManualDocument; chunks: DocumentChunk[] }>(`/api/v1/manuals/${docId}/chunks`),
  searchClauses: (q: string, mode = "fieldpulse_full", category?: string) => {
    const sp = new URLSearchParams({ q, mode });
    if (category && category !== "All") sp.set("category", category);
    return requestJson<{
      query: string;
      mode: string;
      results: Array<{
        chunk_id: string;
        document_title: string;
        appliance_category: string;
        brand: string;
        page_number: number;
        section_title: string;
        content: string;
        score: number;
        channels: string[];
      }>;
    }>(`/api/v1/manuals/search/clauses?${sp.toString()}`);
  },
  uploadManual: async (formData: FormData): Promise<ManualDocument> => {
    const res = await fetch(`${API_URL}/api/v1/manuals/upload`, {
      method: "POST",
      headers: { ...authHeaders() },
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: `Upload failed (${res.status})` }));
      throw new Error(err.detail || "Upload failed");
    }
    return res.json();
  },
  deleteManual: (id: string) => requestJson<void>(`/api/v1/manuals/${id}`, { method: "DELETE" }),

  graphOverview: (category?: string) => {
    const qs = category && category !== "All" ? `?category=${encodeURIComponent(category)}` : "";
    return requestJson<GraphPayload>(`/api/v1/graph/overview${qs}`);
  },

  analyzeImage: async (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    const res = await fetch(`${API_URL}/api/v1/multimodal/analyze-image`, {
      method: "POST",
      body: formData,
    });
    if (!res.ok) throw new Error("Image inspection failed");
    return res.json() as Promise<{ analysis: string; provider: string }>;
  },

  transcribeAudio: async (blob: Blob, ext: string) => {
    const formData = new FormData();
    formData.append("file", blob, `recording.${ext}`);
    const res = await fetch(`${API_URL}/api/v1/multimodal/transcribe`, {
      method: "POST",
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Audio transcription unavailable" }));
      throw new Error(err.detail);
    }
    return res.json() as Promise<{ text: string; provider: string }>;
  },

  login: (email: string, password: string) =>
    requestJson<{ access_token: string; user: AuthUser }>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  register: (payload: { email: string; full_name: string; password: string; organization: string }) =>
    requestJson<{ access_token: string; user: AuthUser }>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  me: () => requestJson<AuthUser>("/api/v1/auth/me"),
};
