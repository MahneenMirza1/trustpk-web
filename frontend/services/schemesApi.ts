/**
 * API service for the TrustPK Government Schemes module.
 */

import { ApiError, apiGet, apiPost, getApiBaseUrl } from "@/services/api";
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
async function adminRequest<T>(token: string, path: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    method,
    headers: {
      Accept: "application/json",
      "X-Admin-Token": token,
      ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });
  if (!response.ok) {
    let message = `Request failed: ${response.status}`;
    try {
      const data = await response.json();
      if (typeof data?.detail === "string") message = data.detail;
      else if (Array.isArray(data?.detail)) message = data.detail.map((d: { msg: string }) => d.msg).join("; ");
    } catch {
      /* non-JSON error */
    }
    throw new ApiError(message, response.status);
  }
  return response.json() as Promise<T>;
}

export const adminApi = {
  stats: (t: string) => adminRequest<AdminStats>(t, "/api/admin/schemes/stats"),
  list: (t: string) => adminRequest<AdminSchemeItem[]>(t, "/api/admin/schemes"),
  get: (t: string, id: number) => adminRequest<AdminSchemeDetail>(t, `/api/admin/schemes/${id}`),
  create: (t: string, body: SchemeWritePayload) =>
    adminRequest<AdminSchemeDetail>(t, "/api/admin/schemes", "POST", body),
  update: (t: string, id: number, body: SchemeWritePayload) =>
    adminRequest<AdminSchemeDetail>(t, `/api/admin/schemes/${id}`, "PUT", body),
  verify: (t: string, id: number, note?: string) =>
    adminRequest<AdminSchemeDetail>(t, `/api/admin/schemes/${id}/verify`, "POST", { note: note || null }),
  setActive: (t: string, id: number, active: boolean) =>
    adminRequest<AdminSchemeDetail>(t, `/api/admin/schemes/${id}/${active ? "activate" : "deactivate"}`, "POST"),
  reviewItems: (t: string, status = "open") =>
    adminRequest<ReviewItem[]>(t, `/api/admin/schemes/review-items?status=${status}`),
  resolveItem: (t: string, id: number, status: "resolved" | "dismissed", note?: string) =>
    adminRequest<ReviewItem>(t, `/api/admin/schemes/review-items/${id}/resolve`, "POST", { status, note: note || null }),
  changeLogs: (t: string) => adminRequest<ChangeLog[]>(t, "/api/admin/schemes/change-logs?limit=200"),
  syncLogs: (t: string) => adminRequest<SyncLog[]>(t, "/api/admin/schemes/sync-logs"),
  runSync: (t: string) => adminRequest<{ message: string }>(t, "/api/admin/schemes/sync", "POST"),
};
