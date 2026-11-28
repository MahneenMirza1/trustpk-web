/**
 * API service for the TrustPK Government Schemes module.
 */

import { apiGet, apiPost, apiRequest } from "@/services/api";
import type {
  AdminSchemeDetail,
  AdminSchemeItem,
  AdminStats,
  ChangeLog,
  EligibilityResult,
  LocationsResponse,
  RecommendationResponse,
  ReviewItem,
  SchemeDetail,
  SchemeFiltersResponse,
  SchemeProfile,
  SchemeSearchParams,
  SchemesListResponse,
  SchemeWritePayload,
  SyncLog,
} from "@/types/scheme";

/** Remove empty values so the backend never receives "" for optional profile fields. */
function cleanProfile(profile: SchemeProfile): SchemeProfile {
  return Object.fromEntries(
    Object.entries(profile).filter(([, v]) => v !== "" && v !== null && v !== undefined)
  ) as SchemeProfile;
}

export async function getSchemes(params: SchemeSearchParams = {}): Promise<SchemesListResponse> {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value === undefined || value === null || value === "") return;
    if (Array.isArray(value)) {
      if (value.length) query.set(key, value.join(","));
      return;
    }
    query.set(key, String(value));
  });
  const qs = query.toString();
  return apiGet<SchemesListResponse>(`/api/schemes${qs ? `?${qs}` : ""}`);
}

export const getSchemeFilters = () => apiGet<SchemeFiltersResponse>("/api/schemes/filters");
export const getSchemeLocations = () => apiGet<LocationsResponse>("/api/schemes/locations");
export const getSchemeDetail = (idOrSlug: string | number) =>
  apiGet<SchemeDetail>(`/api/schemes/${encodeURIComponent(String(idOrSlug))}`);

export const checkSchemeEligibility = (idOrSlug: string | number, profile: SchemeProfile) =>
  apiPost<EligibilityResult>(
    `/api/schemes/${encodeURIComponent(String(idOrSlug))}/eligibility`,
    cleanProfile(profile)
  );

export const getRecommendations = (profile: SchemeProfile, limit = 9) =>
  apiPost<RecommendationResponse>("/api/schemes/recommendations", {
    profile: cleanProfile(profile),
    limit,
  });

// ------------------------------------------------------------------ admin
/** Admin endpoints use the logged-in admin session (HttpOnly cookie) and the CSRF header. */
const adminRequest = <T,>(path: string, method = "GET", body?: unknown) => apiRequest<T>(path, method, body);

export const adminApi = {
  stats: () => adminRequest<AdminStats>("/api/admin/schemes/stats"),
  list: () => adminRequest<AdminSchemeItem[]>("/api/admin/schemes"),
  get: (id: number) => adminRequest<AdminSchemeDetail>(`/api/admin/schemes/${id}`),
  create: (body: SchemeWritePayload) =>
    adminRequest<AdminSchemeDetail>("/api/admin/schemes", "POST", body),
  update: (id: number, body: SchemeWritePayload) =>
    adminRequest<AdminSchemeDetail>(`/api/admin/schemes/${id}`, "PUT", body),
  verify: (id: number, note?: string) =>
    adminRequest<AdminSchemeDetail>(`/api/admin/schemes/${id}/verify`, "POST", { note: note || null }),
  setActive: (id: number, active: boolean) =>
    adminRequest<AdminSchemeDetail>(`/api/admin/schemes/${id}/${active ? "activate" : "deactivate"}`, "POST"),
  reviewItems: (status = "open") =>
    adminRequest<ReviewItem[]>(`/api/admin/schemes/review-items?status=${status}`),
  resolveItem: (id: number, status: "resolved" | "dismissed", note?: string) =>
    adminRequest<ReviewItem>(`/api/admin/schemes/review-items/${id}/resolve`, "POST", { status, note: note || null }),
  changeLogs: () => adminRequest<ChangeLog[]>("/api/admin/schemes/change-logs?limit=200"),
  syncLogs: () => adminRequest<SyncLog[]>("/api/admin/schemes/sync-logs"),
  runSync: () => adminRequest<{ message: string }>("/api/admin/schemes/sync", "POST"),
};
