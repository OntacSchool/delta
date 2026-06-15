const BASE = "/api";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error((detail as any).detail || `${res.status} ${res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export interface AuthStatus {
  mode: string;
  configured_mode: string;
  available: boolean;
  authenticated: boolean;
  version: string;
  providers: string[];
  model: string;
  detail: string;
}

export interface Step {
  id: number;
  seq: number;
  title: string;
  detail: string;
  status: string;
  result_summary: string;
  diff_text: string;
  model_used: string;
  error: string;
}

export interface Plan {
  plan_id: number | null;
  summary: string;
  steps: Step[];
}

export interface Goal {
  id: number;
  created_at: string;
  goal_text: string;
  target_dir: string;
  status: string;
  options: Record<string, unknown>;
  plan?: Plan | null;
}

export interface MemoryEntry {
  target_dir: string;
  last_goal_id: number | null;
  updated_at: string;
  summary: Record<string, unknown>;
}

export const api = {
  authStatus: () => req<AuthStatus>("/auth/status"),
  createGoal: (goal: string, target_dir: string, options: Record<string, unknown> = {}) =>
    req<Goal>("/goals", {
      method: "POST",
      body: JSON.stringify({ goal, target_dir, options }),
    }),
  listGoals: () => req<Goal[]>("/goals"),
  getGoal: (id: number) => req<Goal>(`/goals/${id}`),
  startRun: (id: number) =>
    req<{ run_id: string; goal_id: number }>(`/goals/${id}/run`, { method: "POST" }),
  stopRun: (runId: string) =>
    req<{ stopped: boolean }>(`/runs/${runId}/stop`, { method: "POST" }),
  memory: () => req<MemoryEntry[]>("/memory"),
};
