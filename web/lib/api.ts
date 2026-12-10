import type {
  Action,
  AuditEntry,
  ChatResponse,
  EvalCase,
  EvalSummary,
  Memory,
  Settings,
  SubjectSummary,
} from "./types";

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Request failed: ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  chat(message: string, history: { role: string; content: string }[]) {
    return request<ChatResponse>("/api/chat", {
      method: "POST",
      body: JSON.stringify({ message, history }),
    });
  },
  remember(text: string) {
    return request<Action[]>("/api/remember", {
      method: "POST",
      body: JSON.stringify({ text }),
    });
  },
  recall(q: string, k = 5) {
    return request<Memory[]>(
      `/api/recall?q=${encodeURIComponent(q)}&k=${k}`
    );
  },
  listMemories(params?: {
    status?: string;
    subject?: string;
    type?: string;
    q?: string;
    limit?: number;
  }) {
    const sp = new URLSearchParams();
    if (params?.status) sp.set("status", params.status);
    if (params?.subject) sp.set("subject", params.subject);
    if (params?.type) sp.set("type", params.type);
    if (params?.q) sp.set("q", params.q);
    if (params?.limit) sp.set("limit", String(params.limit));
    const qs = sp.toString();
    return request<Memory[]>(`/api/memories${qs ? `?${qs}` : ""}`);
  },
  getMemory(id: string) {
    return request<{ memory: Memory; audit: AuditEntry[] }>(
      `/api/memories/${encodeURIComponent(id)}`
    );
  },
  forgetMemory(id: string) {
    return request<{ forgotten: string }>(
      `/api/memories/${encodeURIComponent(id)}`,
      { method: "DELETE" }
    );
  },
  listSubjects() {
    return request<SubjectSummary[]>("/api/subjects");
  },
  getHistory(subject: string) {
    return request<Memory[]>(
      `/api/history/${encodeURIComponent(subject)}`
    );
  },
  listAudit(params?: { action?: string; policy?: string; limit?: number }) {
    const sp = new URLSearchParams();
    if (params?.action) sp.set("action", params.action);
    if (params?.policy) sp.set("policy", params.policy);
    if (params?.limit) sp.set("limit", String(params.limit));
    const qs = sp.toString();
    return request<AuditEntry[]>(`/api/audit${qs ? `?${qs}` : ""}`);
  },
  runMaintenance() {
    return request<unknown[]>("/api/maintenance", { method: "POST" });
  },
  getSettings() {
    return request<Settings>("/api/settings");
  },
  updateSettings(body: Partial<Settings>) {
    return request<Settings>("/api/settings", {
      method: "PUT",
      body: JSON.stringify(body),
    });
  },
  loadDemo(scenario = "chennai") {
    return request<{ scenario: string; actions: Action[] }>("/api/demo", {
      method: "POST",
      body: JSON.stringify({ scenario }),
    });
  },
  resetStore() {
    return request<{ status: string }>("/api/reset", { method: "POST" });
  },
  getEvalSummary() {
    return request<EvalSummary>("/api/eval/summary");
  },
  getEvalCases(params?: { system?: string; kind?: string; verdict?: string }) {
    const sp = new URLSearchParams();
    if (params?.system) sp.set("system", params.system);
    if (params?.kind) sp.set("kind", params.kind);
    if (params?.verdict) sp.set("verdict", params.verdict);
    const qs = sp.toString();
    return request<EvalCase[]>(`/api/eval/cases${qs ? `?${qs}` : ""}`);
  },
};
