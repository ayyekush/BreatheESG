const API_BASE = import.meta.env.VITE_API_URL || "";

function apiUrl(path: string) {
  if (API_BASE) return `${API_BASE}${path}`;
  return path;
}

function getCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp(`(^| )${name}=([^;]+)`));
  return match ? decodeURIComponent(match[2]) : null;
}

export async function ensureCsrf() {
  await fetch(apiUrl("/api/auth/csrf/"), { credentials: "include" });
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };
  if (options.body && !(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  const csrf = getCookie("csrftoken");
  if (csrf && options.method && options.method !== "GET") {
    headers["X-CSRFToken"] = csrf;
  }
  const res = await fetch(apiUrl(path), {
    ...options,
    credentials: "include",
    headers,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || JSON.stringify(err));
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export interface User {
  id: number;
  username: string;
  first_name?: string;
  role: string;
  tenant: string;
}

export interface DashboardStats {
  pending_count: number;
  failed_count: number;
  suspicious_count: number;
  approved_count: number;
  runs_by_source: Record<string, number>;
}

export interface DataSource {
  id: number;
  source_type: string;
  source_type_label: string;
  name: string;
}

export interface IngestionRun {
  id: number;
  source_type: string;
  data_source_label: string;
  status: string;
  file_name: string;
  row_count: number;
  success_count: number;
  failed_count: number;
  created_at: string;
}

export interface Activity {
  id: number;
  quantity: string | null;
  unit: string;
  period_start: string | null;
  period_end: string | null;
  scope: string;
  scope_label: string;
  category: string;
  facility_plant: string;
  source_type: string;
  description: string;
  review_status: string;
  review_status_label: string;
  suspicious_flags: string[];
  suspicious_flag_labels: string[];
  is_suspicious: boolean;
  normalized_extra: Record<string, unknown>;
  raw?: {
    raw_data: Record<string, string>;
    parse_errors: string[];
    parse_status: string;
  };
}

export interface AuditEvent {
  id: number;
  action: string;
  notes: string;
  username: string;
  created_at: string;
}
