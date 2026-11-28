import { apiRequest } from "./api";
import type { AdminUser, AuthEvent, AuthUser, MessageResponse, OtpPurpose, SessionInfo } from "@/types/auth";

/** Authentication API. The session lives in an HttpOnly cookie; nothing is stored in localStorage. */
export const authApi = {
  signup: (full_name: string, email: string, password: string) =>
    apiRequest<MessageResponse>("/api/auth/signup", "POST", { full_name, email, password }),
  verifyEmail: (email: string, code: string) =>
    apiRequest<MessageResponse>("/api/auth/verify-email", "POST", { email, code }),
  resendCode: (email: string, purpose: OtpPurpose = "verify_email") =>
    apiRequest<MessageResponse>("/api/auth/resend-code", "POST", { email, purpose }),
  login: (email: string, password: string) =>
    apiRequest<AuthUser>("/api/auth/login", "POST", { email, password }),
  adminLogin: (email: string, password: string) =>
    apiRequest<AuthUser>("/api/auth/admin/login", "POST", { email, password }),
  forgotPassword: (email: string) =>
    apiRequest<MessageResponse>("/api/auth/forgot-password", "POST", { email }),
  resetPassword: (email: string, code: string, new_password: string) =>
    apiRequest<MessageResponse>("/api/auth/reset-password", "POST", { email, code, new_password }),
  me: () => apiRequest<AuthUser>("/api/auth/me"),
  updateProfile: (full_name: string) => apiRequest<AuthUser>("/api/auth/me", "PATCH", { full_name }),
  changePassword: (current_password: string, new_password: string) =>
    apiRequest<MessageResponse>("/api/auth/change-password", "POST", { current_password, new_password }),
  sessions: () => apiRequest<SessionInfo[]>("/api/auth/sessions"),
  logout: () => apiRequest<MessageResponse>("/api/auth/logout", "POST"),
  logoutAll: () => apiRequest<MessageResponse>("/api/auth/logout-all", "POST"),
};

export const adminUsersApi = {
  list: (q = "") => apiRequest<AdminUser[]>(`/api/admin/users${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  events: (limit = 100) => apiRequest<AuthEvent[]>(`/api/admin/users/auth-events?limit=${limit}`),
  setActive: (id: number, active: boolean) =>
    apiRequest<AdminUser>(`/api/admin/users/${id}/${active ? "activate" : "deactivate"}`, "POST"),
};

/** Same rules as the backend validator, for instant feedback (the backend still decides). */
export function passwordProblem(password: string): string | null {
  if (password.length < 8 || password.length > 128) return "Use 8-128 characters.";
  if (!/[A-Za-z]/.test(password) || !/\d/.test(password)) return "Include at least one letter and one number.";
  if (password !== password.trim()) return "Remove spaces at the start or end.";
  return null;
}
