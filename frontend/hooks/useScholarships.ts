"use client";

import { useCallback, useEffect, useState } from "react";
import { getScholarshipFilters, getScholarships, getScholarshipStats } from "@/services/scholarshipsApi";
import type {
  ScholarshipDashboardStats,
  ScholarshipFilterOptions,
  ScholarshipListItem,
  ScholarshipSearchParams,
} from "@/types/scholarship";

export type ScholarshipFilterState = Required<
  Pick<ScholarshipSearchParams, "q" | "country" | "university" | "degree" | "field" | "funding" | "provider" |
    "province" | "application_status" | "sort">
> & {
  max_min_cgpa: string;
  ielts: "" | "required" | "not_required";
  program_type: "" | "coursework" | "research";
  deadline_within: "" | "30" | "60" | "90";
  show_expired: boolean;
};

export const DEFAULT_SCHOLARSHIP_FILTERS: ScholarshipFilterState = {
  q: "",
  country: "",
  university: "",
  degree: "",
  field: "",
  funding: "",
  provider: "",
  province: "",
  application_status: "",
  sort: "relevance",
  max_min_cgpa: "",
  ielts: "",
  program_type: "",
  deadline_within: "",
  show_expired: false,
};

const PAGE_SIZE = 12;

function addDays(days: number) {
  const d = new Date();
  d.setDate(d.getDate() + days);
  return d.toISOString().slice(0, 10);
}

export function useScholarships() {
  const [filters, setFilters] = useState<ScholarshipFilterState>(DEFAULT_SCHOLARSHIP_FILTERS);
  const [page, setPage] = useState(1);
  const [items, setItems] = useState<ScholarshipListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [searchMethod, setSearchMethod] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [options, setOptions] = useState<ScholarshipFilterOptions | null>(null);
  const [stats, setStats] = useState<ScholarshipDashboardStats | null>(null);

  useEffect(() => {
    getScholarshipFilters().then(setOptions).catch(() => undefined);
    getScholarshipStats().then(setStats).catch(() => undefined);
  }, []);

  const fetchList = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await getScholarships({
        q: filters.q || undefined,
        country: filters.country || undefined,
        university: filters.university || undefined,
        degree: filters.degree || undefined,
        field: filters.field || undefined,
        funding: filters.funding || undefined,
        provider: filters.provider || undefined,
        province: filters.province || undefined,
        application_status: filters.application_status || undefined,
        max_min_cgpa: filters.max_min_cgpa ? Number(filters.max_min_cgpa) : undefined,
        ielts: filters.ielts || undefined,
        program_type: filters.program_type || undefined,
        deadline_before: filters.deadline_within ? addDays(Number(filters.deadline_within)) : undefined,
        show_expired: filters.show_expired || undefined,
        sort: filters.sort,
        page,
        page_size: PAGE_SIZE,
      });
      setItems(res.items);
      setTotal(res.total);
      setTotalPages(res.total_pages);
      setSearchMethod(res.search_method);
    } catch {
      setError("Unable to load scholarships right now. Please check your connection and try again.");
    } finally {
      setLoading(false);
    }
  }, [filters, page]);

  useEffect(() => {
    fetchList();
  }, [fetchList]);

  return {
    filters,
    updateFilters: (patch: Partial<ScholarshipFilterState>) => {
      setFilters((f) => ({ ...f, ...patch }));
      setPage(1);
    },
    resetFilters: () => {
      setFilters(DEFAULT_SCHOLARSHIP_FILTERS);
      setPage(1);
    },
    items,
    total,
    totalPages,
    page,
    setPage,
    loading,
    error,
    refetch: fetchList,
    options,
    stats,
    searchMethod,
  };
}
