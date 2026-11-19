"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { readQueryParam } from "@/lib/urlQuery";
import { getSchemeFilters, getSchemeLocations, getSchemes } from "@/services/schemesApi";
import type {
  LocationsResponse,
  SchemeFiltersResponse,
  SchemeListItem,
  SchemeProfile,
} from "@/types/scheme";

export type SchemeFilterState = {
  q: string;
  region: string; // "All" or a region
  district: string;
  city: string;
  includeFederal: boolean;
  category: string;
  programStatus: string;
  applicationStatus: string;
  showExpired: boolean;
  bookmarkedOnly: boolean;
  sort: "relevance" | "deadline" | "name" | "recent";
};

export const DEFAULT_SCHEME_FILTERS: SchemeFilterState = {
  q: "",
  region: "All",
  district: "",
  city: "",
  includeFederal: true,
  category: "",
  programStatus: "",
  applicationStatus: "",
  showExpired: false,
  bookmarkedOnly: false,
  sort: "relevance",
};

const PAGE_SIZE = 12;

export function useSchemes(bookmarkIds: number[]) {
  const [filters, setFilters] = useState<SchemeFilterState>(DEFAULT_SCHEME_FILTERS);
  const [page, setPage] = useState(1);
  const [schemes, setSchemes] = useState<SchemeListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filterOptions, setFilterOptions] = useState<SchemeFiltersResponse | null>(null);
  const [locations, setLocations] = useState<LocationsResponse | null>(null);

  useEffect(() => {
    let mounted = true;
    Promise.all([getSchemeFilters(), getSchemeLocations()])
      .then(([f, l]) => {
        if (!mounted) return;
        setFilterOptions(f);
        setLocations(l);
      })
      .catch((err) => console.warn("Could not load scheme filter metadata:", err));
    return () => {
      mounted = false;
    };
  }, []);

  const requestSeq = useRef(0);

  // Pre-fill the search from ?q= (e.g. links from the homepage search).
  useEffect(() => {
    const q = readQueryParam();
    if (q) setFilters((f) => ({ ...f, q }));
  }, []);

  const bookmarkKey = filters.bookmarkedOnly ? bookmarkIds.join(",") : "";

  const fetchSchemes = useCallback(async () => {
    if (filters.bookmarkedOnly && bookmarkIds.length === 0) {
      setSchemes([]);
      setTotal(0);
      setTotalPages(1);
      setLoading(false);
      return;
    }
    const id = ++requestSeq.current;
    setLoading(true);
    setError(null);
    try {
      const res = await getSchemes({
        q: filters.q || undefined,
        region: filters.region !== "All" ? filters.region : undefined,
        district: filters.district || undefined,
        city: filters.city || undefined,
        include_federal: filters.includeFederal,
        category: filters.category || undefined,
        program_status: filters.programStatus || undefined,
        application_status: filters.applicationStatus || undefined,
        show_expired: filters.showExpired,
        ids: filters.bookmarkedOnly ? bookmarkIds : undefined,
        sort: filters.sort,
        page,
        page_size: PAGE_SIZE,
      });
      if (id !== requestSeq.current) return; // a newer request superseded this one
      setSchemes(res.items);
      setTotal(res.total);
      setTotalPages(res.total_pages);
    } catch (err) {
      if (id !== requestSeq.current) return;
      console.error("Error loading government schemes:", err);
      setError("Unable to load government schemes right now. Please check your connection and try again.");
    } finally {
      if (id === requestSeq.current) setLoading(false);
    }
    // bookmarkKey captures bookmark changes only when the bookmark filter is on
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filters, page, bookmarkKey]);

  useEffect(() => {
    fetchSchemes();
  }, [fetchSchemes]);

  const updateFilters = useCallback((patch: Partial<SchemeFilterState>) => {
    setFilters((prev) => {
      const next = { ...prev, ...patch };
      // Dependent filters: region -> district -> city
      if (patch.region !== undefined && patch.region !== prev.region) {
        next.district = "";
        next.city = "";
      }
      if (patch.district !== undefined && patch.district !== prev.district) {
        next.city = "";
      }
      return next;
    });
    setPage(1);
  }, []);

  const applyProfileLocation = useCallback((profile: SchemeProfile) => {
    setFilters((prev) => ({
      ...prev,
      region: profile.region || "All",
      district: profile.district || "",
      city: profile.city || "",
    }));
    setPage(1);
  }, []);

  const districtOptions = useMemo(() => {
    if (!locations || filters.region === "All" || filters.region === "Federal") return [];
    return Object.keys(locations.locations[filters.region] || {}).sort();
  }, [locations, filters.region]);

  const cityOptions = useMemo(() => {
    if (!locations || !filters.district) return [];
    return locations.locations[filters.region]?.[filters.district] || [];
  }, [locations, filters.region, filters.district]);

  return {
    filters,
    updateFilters,
    resetFilters: () => {
      setFilters(DEFAULT_SCHEME_FILTERS);
      setPage(1);
    },
    applyProfileLocation,
    schemes,
    total,
    totalPages,
    page,
    setPage,
    loading,
    error,
    refetch: fetchSchemes,
    filterOptions,
    locations,
    districtOptions,
    cityOptions,
  };
}
