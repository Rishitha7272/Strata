export type ActionType =
  | "RETAIN"
  | "UPDATE"
  | "ARCHIVE"
  | "NOOP"
  | "CONSOLIDATE"
  | "FORGET";

export interface Memory {
  id: string;
  text: string;
  subject: string;
  type: string;
  status: string;
  confidence: number;
  valid_from: string | null;
  valid_to: string | null;
  expires_at: string | null;
  access_count: number;
  last_accessed: string | null;
  merged_into: string | null;
  label?: string;
}

export interface Action {
  action: ActionType | string;
  fact: string;
  id: string;
  reason: string;
}

export interface AuditEntry {
  time: string;
  action: ActionType | string;
  memory_id: string;
  old_text: string | null;
  new_text: string | null;
  reason: string;
  policy: string;
}

export interface ToolCallLog {
  name: string;
  args: Record<string, unknown>;
  result: string;
}

export interface ChatResponse {
  reply: string;
  tool_calls: ToolCallLog[];
  actions: Action[];
  used_memories: Memory[];
}

export interface SubjectSummary {
  subject: string;
  active: number;
  archived: number;
}

export interface Settings {
  policy: "rules" | "llm" | "learned" | string;
  day_offset: number;
}

export interface EvalMetrics {
  n: number;
  qa_acc: number;
  current_acc: number;
  stale_err: number;
  temporal_acc: number;
  expired_acc: number;
  merged_acc: number;
  duplicate_acc: number;
  mem_size: number;
  remember_ms: number;
  recall_ms: number;
}

export interface EvalSummary {
  main: Record<string, EvalMetrics>;
  ablations: Record<string, EvalMetrics>;
}

export interface EvalCase {
  id: number;
  kind: string;
  question: string;
  gold: string;
  stale: string;
  context: string;
  answer: string;
  verdict: string;
  size: number;
  remember_ms: number;
  recall_ms: number;
  actions: string[];
}
