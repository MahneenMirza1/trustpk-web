"use client";

import { useEffect, useState } from "react";
import { Bookmark, Layers, MapPin, RotateCcw, Search } from "lucide-react";
import { Button } from "@/components/common/Button";
import { DEFAULT_SCHEME_FILTERS, type SchemeFilterState } from "@/hooks/useSchemes";
import type { SchemeFiltersResponse } from "@/types/scheme";
import { SCHEME_CATEGORIES, SCHEME_REGIONS } from "@/types/scheme";

type SchemeFiltersProps = {
  filters: SchemeFilterState;
  filterOptions: SchemeFiltersResponse | null;
  districtOptions: string[];
  cityOptions: string[];
  bookmarkCount: number;
  totalResults: number;
  onChange: (patch: Partial<SchemeFilterState>) => void;
  onReset: () => void;
};

const labelCls = "flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-ink-muted";
const selectCls =
  "w-full rounded-xl border border-surface-border bg-white px-3.5 py-2.5 text-sm font-medium text-navy shadow-sm transition hover:border-brand-300 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-200 disabled:cursor-not-allowed disabled:bg-page disabled:text-ink-subtle";
const chipSelectCls =
  "rounded-lg border border-surface-border bg-page px-3 py-1.5 text-xs font-medium text-navy transition hover:border-brand-300 focus:outline-none";

export function SchemeFilters({
  filters,
  filterOptions,
  districtOptions,
  cityOptions,
  bookmarkCount,
  totalResults,
  onChange,
  onReset,
}: SchemeFiltersProps) {
  const [keyword, setKeyword] = useState(filters.q);
  useEffect(() => setKeyword(filters.q), [filters.q]);

  const count = (list: { value: string; count: number }[] | undefined, value: string) =>
    list?.find((x) => x.value === value)?.count;

  const isRegional = filters.region !== "All" && filters.region !== "Federal";
  const hasActive = JSON.stringify(filters) !== JSON.stringify(DEFAULT_SCHEME_FILTERS);

  return (
    <div className="rounded-2xl border border-surface-border bg-white p-5 shadow-card sm:p-6 lg:p-7">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          onChange({ q: keyword.trim() });
        }}
        className="space-y-4"
      >
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-12 lg:items-end">
          <div className="space-y-1.5 sm:col-span-2 lg:col-span-4">
            <label htmlFor="scheme-search" className={labelCls}>
              <Search className="h-3.5 w-3.5 text-brand-600" />
              Search Schemes
            </label>
            <div className="relative">
              <input
                id="scheme-search"
                type="text"
                value={keyword}
                maxLength={100}
                onChange={(e) => setKeyword(e.target.value)}
                placeholder="e.g. Kafaalat, scholarship, housing, disability"
                className="w-full rounded-xl border border-surface-border bg-white py-2.5 pl-3.5 pr-14 text-sm text-navy placeholder:text-ink-subtle shadow-sm transition hover:border-brand-300 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-200"
              />
              {keyword && (
                <button
                  type="button"
                  onClick={() => {
                    setKeyword("");
                    onChange({ q: "" });
                  }}
                  className="absolute inset-y-0 right-0 flex items-center pr-3 text-xs text-ink-subtle hover:text-ink"
                >
                  Clear
                </button>
              )}
            </div>
          </div>

          <div className="space-y-1.5 lg:col-span-2">
            <label htmlFor="scheme-region" className={labelCls}>
              <MapPin className="h-3.5 w-3.5 text-brand-600" />
              Region
            </label>
            <select
              id="scheme-region"
              value={filters.region}
              onChange={(e) => onChange({ region: e.target.value })}
              className={selectCls}
            >
              <option value="All">All Regions</option>
              {SCHEME_REGIONS.map((r) => {
                const c = count(filterOptions?.regions, r);
                return (
                  <option key={r} value={r}>
                    {r}
                    {c ? ` (${c})` : ""}
                  </option>
                );
              })}
            </select>
          </div>

          <div className="space-y-1.5 lg:col-span-2">
            <label htmlFor="scheme-district" className={labelCls}>
              District
            </label>
            <select
              id="scheme-district"
              value={filters.district}
              disabled={!isRegional}
              onChange={(e) => onChange({ district: e.target.value })}
              className={selectCls}
            >
              <option value="">{isRegional ? "All Districts" : "Select a province first"}</option>
              {districtOptions.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1.5 lg:col-span-2">
            <label htmlFor="scheme-city" className={labelCls}>
              City
            </label>
            <select
              id="scheme-city"
              value={filters.city}
              disabled={!filters.district}
              onChange={(e) => onChange({ city: e.target.value })}
              className={selectCls}
            >
              <option value="">{filters.district ? "All Cities" : "Select a district first"}</option>
              {cityOptions.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>

          <div className="lg:col-span-2">
            <Button type="submit" className="w-full gap-2 rounded-xl py-2.5 font-semibold shadow-sm">
              <Search className="h-4 w-4" />
              Search
            </Button>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-surface-border/80 pt-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1 text-xs font-semibold text-ink-muted">
              <Layers className="h-3.5 w-3.5 text-brand-600" />
            </span>
            <select
              aria-label="Filter by category"
              value={filters.category}
              onChange={(e) => onChange({ category: e.target.value })}
              className={chipSelectCls}
            >
              <option value="">All Categories</option>
              {SCHEME_CATEGORIES.map((c) => {
                const n = count(filterOptions?.categories, c);
                return (
                  <option key={c} value={c}>
                    {c}
                    {n ? ` (${n})` : ""}
                  </option>
                );
              })}
            </select>

            <select
              aria-label="Filter by program status"
              value={filters.programStatus}
              onChange={(e) => onChange({ programStatus: e.target.value })}
              className={chipSelectCls}
            >
              <option value="">Program: Active & Pending</option>
              <option value="Active">Active</option>
              <option value="Verification Pending">Verification Pending</option>
              <option value="Suspended">Suspended</option>
              <option value="Expired">Expired</option>
            </select>

            <select
              aria-label="Filter by application status"
              value={filters.applicationStatus}
              onChange={(e) => onChange({ applicationStatus: e.target.value })}
              className={chipSelectCls}
            >
              <option value="">Applications: Any</option>
              <option value="Open">Open</option>
              <option value="Rolling">Ongoing Enrolment</option>
              <option value="Closed">Closed</option>
              <option value="Unknown">Not Published</option>
            </select>

            <select
              aria-label="Sort schemes"
              value={filters.sort}
              onChange={(e) => onChange({ sort: e.target.value as SchemeFilterState["sort"] })}
              className={chipSelectCls}
            >
              <option value="relevance">Sort: Recommended</option>
              <option value="deadline">Sort: Nearest Deadline</option>
              <option value="recent">Sort: Recently Verified</option>
              <option value="name">Sort: A–Z</option>
            </select>

            {isRegional && (
              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs text-ink-muted transition hover:bg-page hover:text-navy">
                <input
                  type="checkbox"
                  checked={filters.includeFederal}
                  onChange={(e) => onChange({ includeFederal: e.target.checked })}
                  className="h-3.5 w-3.5 rounded border-surface-border text-brand-600 focus:ring-brand-400"
                />
                Include federal schemes
              </label>
            )}

            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs text-ink-muted transition hover:bg-page hover:text-navy">
              <input
                type="checkbox"
                checked={filters.showExpired}
                onChange={(e) => onChange({ showExpired: e.target.checked })}
                className="h-3.5 w-3.5 rounded border-surface-border text-brand-600 focus:ring-brand-400"
              />
              Show expired
            </label>

            <button
              type="button"
              onClick={() => onChange({ bookmarkedOnly: !filters.bookmarkedOnly })}
              className={[
                "inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold transition",
                filters.bookmarkedOnly
                  ? "border-brand-300 bg-brand-50 text-brand-700"
                  : "border-surface-border bg-white text-ink-muted hover:border-brand-300 hover:text-navy",
              ].join(" ")}
              aria-pressed={filters.bookmarkedOnly}
            >
              <Bookmark className={`h-3.5 w-3.5 ${filters.bookmarkedOnly ? "fill-brand-600 text-brand-600" : ""}`} />
              Saved ({bookmarkCount})
            </button>
          </div>

          <div className="flex items-center gap-2">
            {hasActive && (
              <button
                type="button"
                onClick={onReset}
                className="inline-flex items-center gap-1 text-xs font-medium text-ink-subtle transition hover:text-danger"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Clear Filters
              </button>
            )}
            <span className="text-xs font-semibold text-ink-muted">
              {totalResults} {totalResults === 1 ? "scheme" : "schemes"} found
            </span>
          </div>
        </div>
      </form>
    </div>
  );
}
