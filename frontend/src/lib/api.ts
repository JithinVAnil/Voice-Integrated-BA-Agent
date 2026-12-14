/**
 * Backend API client for the Voice-Integrated Business Analyst Agent.
 * All AI, consent, RBAC, and database operations are handled by FastAPI.
 * No Azure/Foundry credentials or direct DB connections exist here.
 */

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1";

export interface ApiError {
  code: string;
  message: string;
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 204) {
    return undefined as T;
  }

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const errMsg = data?.error?.message || data?.detail || "Request failed";
    throw new Error(errMsg);
  }
  return data as T;
}

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  auth_provider: string;
  is_active: boolean;
  created_at: string;
}

export interface Project {
  id: string;
  name: string;
  description: string | null;
  status: "ACTIVE" | "ARCHIVED" | "COMPLETED";
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface Stakeholder {
  id: string;
  project_id: string;
  user_id: string | null;
  display_name: string;
  job_title: string | null;
  department: string | null;
  identified_autonomously: boolean;
  roles: { id: string; role: string; is_confirmed: boolean }[];
}

export interface DiscussionItem {
  id: string;
  project_id: string;
  stakeholder_id: string;
  mode: "VOICE" | "TEXT";
  status: "PENDING_CONSENT" | "IN_PROGRESS" | "COMPLETED" | "ABORTED";
  started_at: string | null;
  ended_at: string | null;
  created_at: string;
}
