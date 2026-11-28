/**
 * Frontend API client for TrustPK backend services.
 * Base URL is determined from NEXT_PUBLIC_API_URL.
 */

const DEFAULT_API_URL = "http://localhost:8000";

export function getApiBaseUrl(): string {
  return process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || DEFAULT_API_URL;
}

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export async function apiGet<T>(path: string, init?: RequestInit): Promise<T> {
  const url = `${getApiBaseUrl()}${path.startsWith("/") ? path : `/${path}`}`;

  const response = await fetch(url, {
    ...init,
    method: "GET",
    headers: {
      Accept: "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  if (!response.ok) {
    throw new ApiError(`Request failed: ${response.status}`, response.status);
  }

  return response.json() as Promise<T>;
}

export async function apiPost<T>(path: string, body?: unknown, init?: RequestInit): Promise<T> {
  const url = `${getApiBaseUrl()}${path.startsWith("/") ? path : `/${path}`}`;

  const response = await fetch(url, {
    ...init,
    method: "POST",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (!response.ok) {
    throw new ApiError(`Request failed: ${response.status}`, response.status);
  }

  return response.json() as Promise<T>;
}

/** Name of the readable cookie holding the session's CSRF token (set by the backend at login). */
const CSRF_COOKIE = "trustpk_csrf";

function readCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.split("; ").find((c) => c.startsWith(`${name}=`));
  return match ? decodeURIComponent(match.slice(name.length + 1)) : null;
}

/** ApiError plus the machine-readable `code` the auth API returns for some errors. */
export class ApiRequestError extends ApiError {
  code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message, status);
    this.name = "ApiRequestError";
    this.code = code;
  }
}

/**
 * Credentialed JSON request for session-authenticated endpoints (auth, admin).
 * Sends the session cookie and, for state-changing methods, the X-CSRF-Token header.
 * Errors carry the backend's message so the UI can show it.
 */
export async function apiRequest<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (method !== "GET") {
    const csrf = readCookie(CSRF_COOKIE);
    if (csrf) headers["X-CSRF-Token"] = csrf;
  }
  let response: Response;
  try {
    response = await fetch(`${getApiBaseUrl()}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
      credentials: "include",
      cache: "no-store",
    });
  } catch {
    throw new ApiRequestError("Could not reach the server. Check your connection and try again.", 0);
  }
  if (!response.ok) {
    let message = `Request failed (${response.status}).`;
    let code: string | undefined;
    try {
      const data = await response.json();
      const detail = data?.detail;
      if (typeof detail === "string") message = detail;
      else if (detail && typeof detail.message === "string") {
        message = detail.message;
        code = detail.code;
      } else if (Array.isArray(detail)) {
        message = detail.map((d: { msg: string }) => d.msg.replace(/^Value error, /, "")).join(" ");
      }
    } catch {
      /* non-JSON error body */
    }
    throw new ApiRequestError(message, response.status, code);
  }
  return response.json() as Promise<T>;
}

export type HealthResponse = {
  status: string;
  service: string;
};

export async function checkApiHealth(): Promise<HealthResponse> {
  return apiGet<HealthResponse>("/api/health");
}
