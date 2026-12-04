import { getApiBaseUrl } from "./api";
import type { AuthUser } from "@/lib/auth";

export type AuthSession = {
  access_token: string;
  token_type: string;
  user: AuthUser;
};

async function readError(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as { detail?: unknown };
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail)) {
      const message = data.detail
        .map((item) => (item && typeof item === "object" && "msg" in item ? String(item.msg) : ""))
        .filter(Boolean)
        .join(" ");
      if (message) return message;
    }
  } catch {
    // The response was not JSON.
  }
  return "Something went wrong. Please try again.";
}

async function authRequest<T>(path: string, body: unknown, token?: string, method?: string): Promise<T> {
  const headers: Record<string, string> = {
    Accept: "application/json",
    "Content-Type": "application/json",
  };
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    method: method || (token && !body ? "GET" : body ? "POST" : "GET"),
    headers,
    body: body ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(await readError(response));
  }
  return response.json() as Promise<T>;
}

export function signup(input: {
  full_name: string;
  email: string;
  password: string;
  confirm_password: string;
}): Promise<AuthUser> {
  return authRequest<AuthUser>("/api/auth/signup", input);
}

export function login(input: { email: string; password: string }): Promise<AuthSession> {
  return authRequest<AuthSession>("/api/auth/login", input);
}

export function fetchCurrentUser(token: string): Promise<AuthUser> {
  return authRequest<AuthUser>("/api/auth/me", undefined, token);
}
