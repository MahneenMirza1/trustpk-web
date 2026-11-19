/**
 * API service for the TrustPK Scholarships module.
 */

import { ApiError, apiGet, apiPost, getApiBaseUrl } from "@/services/api";
import type {
  AdminScholarshipDetail,
  AdminScholarshipItem,
  DuplicatePair,
  MatchResponse,
  ScholarshipAdminStats,
  ScholarshipCandidate,
  ScholarshipChangeLog,
  ScholarshipDashboardStats,
  ScholarshipDetail,
  ScholarshipEligibility,
  ScholarshipFilterOptions,
  ScholarshipListItem,
  ScholarshipReviewItem,
  ScholarshipSearchParams,
  ScholarshipsListResponse,
  ScholarshipSyncLog,
  ScholarshipWritePayload,
  StudentProfile,
} from "@/types/scholarship";

function clean<T extends object>(obj: T): T {
  return Object.fromEntries(
    Object.entries(obj).filter(([, v]) => v !== "" && v !== null && v !== undefined && !(Array.isArray(v) && v.length === 0))
  ) as T;
}

export async function getScholarships(params: ScholarshipSearchParams = {}): Promise<ScholarshipsListResponse> {
  const query = new URLSearchParams();
  Object.entries(clean(params)).forEach(([k, v]) => query.set(k, Array.isArray(v) ? v.join(",") : String(v)));
  const qs = query.toString();
  return apiGet<ScholarshipsListResponse>(`/api/scholarships${qs ? `?${qs}` : ""}`);
}

export const getScholarshipFilters = () => apiGet<ScholarshipFilterOptions>("/api/scholarships/filters");
export const getScholarshipStats = () => apiGet<ScholarshipDashboardStats>("/api/scholarships/stats");
export const getScholarshipCalendar = (start: string, end: string) =>
  apiGet<ScholarshipListItem[]>(`/api/scholarships/calendar?start=${start}&end=${end}`);
export const getScholarship = (idOrSlug: string | number) =>
  apiGet<ScholarshipDetail>(`/api/scholarships/${encodeURIComponent(String(idOrSlug))}`);
export const checkScholarshipEligibility = (idOrSlug: string | number, profile: StudentProfile) =>
  apiPost<ScholarshipEligibility>(`/api/scholarships/${encodeURIComponent(String(idOrSlug))}/eligibility`, clean(profile));
export const getScholarshipMatches = (profile: StudentProfile, limit = 12) =>
  apiPost<MatchResponse>("/api/scholarships/matches", { profile: clean(profile), limit });

// ------------------------------------------------------------------ admin
async function admin<T>(token: string, path: string, method = "GET", body?: unknown): Promise<T> {
  const res = await fetch(`${getApiBaseUrl()}/api/admin/scholarships${path}`, {
    method,
    headers: {
      Accept: "application/json",
      "X-Admin-Token": token,
      ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });
  if (!res.ok) {
    let message = `Request failed: ${res.status}`;
    try {
      const data = await res.json();
      if (typeof data?.detail === "string") message = data.detail;
      else if (Array.isArray(data?.detail)) message = data.detail.map((d: { msg: string }) => d.msg).join("; ");
    } catch {
      /* ignore */
    }
    throw new ApiError(message, res.status);
  }
  return res.json() as Promise<T>;
}

export const scholarshipAdminApi = {
  stats: (t: string) => admin<ScholarshipAdminStats>(t, "/stats"),
  list: (t: string) => admin<AdminScholarshipItem[]>(t, ""),
  get: (t: string, id: number) => admin<AdminScholarshipDetail>(t, `/${id}`),
  create: (t: string, body: ScholarshipWritePayload) => admin<AdminScholarshipDetail>(t, "", "POST", body),
  update: (t: string, id: number, body: ScholarshipWritePayload) => admin<AdminScholarshipDetail>(t, `/${id}`, "PUT", body),
  remove: (t: string, id: number) => admin<{ message: string }>(t, `/${id}`, "DELETE"),
  verify: (t: string, id: number, note?: string) => admin<AdminScholarshipDetail>(t, `/${id}/verify`, "POST", { note: note || null }),
  action: (t: string, id: number, action: "activate" | "deactivate" | "expire") =>
    admin<AdminScholarshipDetail>(t, `/${id}/${action}`, "POST"),
  reviewItems: (t: string) => admin<ScholarshipReviewItem[]>(t, "/review-items"),
  resolveItem: (t: string, id: number, status: "resolved" | "dismissed", note?: string) =>
    admin<ScholarshipReviewItem>(t, `/review-items/${id}/resolve`, "POST", { status, note: note || null }),
  candidates: (t: string) => admin<ScholarshipCandidate[]>(t, "/candidates"),
  approve: (t: string, ids: number[]) => admin<ScholarshipCandidate[]>(t, "/candidates/approve", "POST", { ids }),
  reject: (t: string, ids: number[], note?: string) =>
    admin<ScholarshipCandidate[]>(t, "/candidates/reject", "POST", { ids, note: note || null }),
  duplicates: (t: string) => admin<DuplicatePair[]>(t, "/duplicates"),
  merge: (t: string, keep_id: number, remove_id: number) =>
    admin<{ message: string }>(t, "/duplicates/merge", "POST", { keep_id, remove_id }),
  changeLogs: (t: string) => admin<ScholarshipChangeLog[]>(t, "/change-logs"),
  syncLogs: (t: string) => admin<ScholarshipSyncLog[]>(t, "/sync-logs"),
  runSync: (t: string) => admin<{ message: string }>(t, "/sync", "POST"),
  applyDateRules: (t: string) => admin<{ updated: number }>(t, "/expire-closed", "POST"),
};
