import type {
  AgentReply,
  Application,
  Dashboard,
  EssayResult,
  InterviewEvaluation,
  InterviewQuestion,
  Match,
  Opportunity,
  Roadmap,
  Student,
  StudentProfile,
} from "./types";

const BASE = process.env.NEXT_PUBLIC_API_BASE || "";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* ignore */
    }
    throw new ApiError(detail, res.status);
  }
  return (await res.json()) as T;
}

export const api = {
  health: () => req<{ status: string; opportunities: number; llm_enabled: boolean }>("/api/health"),
  demoStudent: () => req<Student>("/api/students/demo"),
  listStudents: () => req<Student[]>("/api/students"),
  createStudent: (profile: StudentProfile, story: string) =>
    req<Student>("/api/students", { method: "POST", body: JSON.stringify({ profile, story }) }),
  dashboard: (id: string) => req<Dashboard>(`/api/students/${id}/dashboard`),
  discover: (id: string, limit = 8) =>
    req<Match[]>(`/api/students/${id}/discover`, { method: "POST", body: JSON.stringify({ limit }) }),
  buildRoadmap: (id: string, limit = 4) =>
    req<Roadmap>(`/api/students/${id}/roadmap`, { method: "POST", body: JSON.stringify({ limit }) }),
  toggleTask: (id: string, taskId: string) =>
    req<Roadmap>(`/api/students/${id}/roadmap/toggle`, {
      method: "POST",
      body: JSON.stringify({ task_id: taskId }),
    }),
  essay: (id: string, opportunityId: string, story: string) =>
    req<EssayResult>(`/api/students/${id}/essay`, {
      method: "POST",
      body: JSON.stringify({ opportunity_id: opportunityId, story }),
    }),
  startInterview: (id: string, opportunityId?: string) =>
    req<{ session_id: string; opportunity_id: string | null; questions: InterviewQuestion[] }>(
      `/api/students/${id}/interview/start`,
      { method: "POST", body: JSON.stringify({ opportunity_id: opportunityId || null }) },
    ),
  evaluateInterview: (id: string, answers: string[], opportunityId?: string, sessionId?: string) =>
    req<InterviewEvaluation>(`/api/students/${id}/interview/evaluate`, {
      method: "POST",
      body: JSON.stringify({ answers, opportunity_id: opportunityId || null, session_id: sessionId || null }),
    }),
  applications: (id: string) => req<Application[]>(`/api/students/${id}/applications`),
  createApplication: (id: string, opportunityId: string, status = "exploring", nextStep = "") =>
    req<Application>(`/api/students/${id}/applications`, {
      method: "POST",
      body: JSON.stringify({ opportunity_id: opportunityId, status, next_step: nextStep }),
    }),
  updateApplication: (appId: string, patch: { status?: string; next_step?: string; notes?: string }) =>
    req<Application>(`/api/applications/${appId}`, { method: "PATCH", body: JSON.stringify(patch) }),
  reminders: (id: string) => req<{ id: string; due_date: string; message: string; done: boolean }[]>(`/api/students/${id}/reminders`),
  completeReminder: (id: string, reminderId: string) =>
    req<{ ok: boolean }>(`/api/students/${id}/reminders/${reminderId}/done`, { method: "POST" }),
  opportunities: (q?: string) =>
    req<Opportunity[]>(`/api/opportunities${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  chat: (studentId: string, message: string) =>
    req<AgentReply>("/api/agent/chat", {
      method: "POST",
      body: JSON.stringify({ student_id: studentId, message }),
    }),
};
