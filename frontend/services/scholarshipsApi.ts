/**
 * API service for the TrustPK Scholarships module.
 */

import { apiGet, apiPost, apiRequest } from "@/services/api";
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
/** Admin endpoints use the logged-in admin session (HttpOnly cookie) and the CSRF header. */
const admin = <T,>(path: string, method = "GET", body?: unknown) =>
  apiRequest<T>(`/api/admin/scholarships${path}`, method, body);

export const scholarshipAdminApi = {
  stats: () => admin<ScholarshipAdminStats>("/stats"),
  list: () => admin<AdminScholarshipItem[]>(""),
  get: (id: number) => admin<AdminScholarshipDetail>(`/${id}`),
  create: (body: ScholarshipWritePayload) => admin<AdminScholarshipDetail>("", "POST", body),
  update: (id: number, body: ScholarshipWritePayload) => admin<AdminScholarshipDetail>(`/${id}`, "PUT", body),
  remove: (id: number) => admin<{ message: string }>(`/${id}`, "DELETE"),
  verify: (id: number, note?: string) => admin<AdminScholarshipDetail>(`/${id}/verify`, "POST", { note: note || null }),
  action: (id: number, action: "activate" | "deactivate" | "expire") =>
    admin<AdminScholarshipDetail>(`/${id}/${action}`, "POST"),
  reviewItems: () => admin<ScholarshipReviewItem[]>("/review-items"),
  resolveItem: (id: number, status: "resolved" | "dismissed", note?: string) =>
    admin<ScholarshipReviewItem>(`/review-items/${id}/resolve`, "POST", { status, note: note || null }),
  candidates: () => admin<ScholarshipCandidate[]>("/candidates"),
  approve: (ids: number[]) => admin<ScholarshipCandidate[]>("/candidates/approve", "POST", { ids }),
  reject: (ids: number[], note?: string) =>
    admin<ScholarshipCandidate[]>("/candidates/reject", "POST", { ids, note: note || null }),
  duplicates: () => admin<DuplicatePair[]>("/duplicates"),
  merge: (keep_id: number, remove_id: number) =>
    admin<{ message: string }>("/duplicates/merge", "POST", { keep_id, remove_id }),
  changeLogs: () => admin<ScholarshipChangeLog[]>("/change-logs"),
  syncLogs: () => admin<ScholarshipSyncLog[]>("/sync-logs"),
  runSync: () => admin<{ message: string }>("/sync", "POST"),
  applyDateRules: () => admin<{ updated: number }>("/expire-closed", "POST"),
};
