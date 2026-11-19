"use client";

import { useEffect, useState } from "react";
import { RotateCcw, Search, SlidersHorizontal, Sparkles } from "lucide-react";
import { Button } from "@/components/common/Button";
import { DEFAULT_SCHOLARSHIP_FILTERS, type ScholarshipFilterState } from "@/hooks/useScholarships";
import type { ScholarshipFilterOptions } from "@/types/scholarship";
import { FUNDING_LABELS, LEVEL_LABELS } from "@/types/scholarship";

type Props = {
  filters: ScholarshipFilterState;
  options: ScholarshipFilterOptions | null;
  total: number;
  searchMethod: string | null;
  onChange: (patch: Partial<ScholarshipFilterState>) => void;
  onReset: () => void;
};

const label = "flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-ink-muted";
const select =
  "w-full rounded-xl border border-surface-border bg-white px-3 py-2.5 text-sm font-medium text-navy shadow-sm transition hover:border-brand-300 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-200";
const chip =
  "rounded-lg border border-surface-border bg-page px-3 py-1.5 text-xs font-medium text-navy transition hover:border-brand-300 focus:outline-none";

const PROVINCES = ["Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan", "Islamabad Capital Territory", "Azad Jammu & Kashmir", "Gilgit-Baltistan"];

export function ScholarshipFilters({ filters, options, total, searchMethod, onChange, onReset }: Props) {
  const [q, setQ] = useState(filters.q);
  const [field, setField] = useState(filters.field);
  const [more, setMore] = useState(false);
  useEffect(() => setQ(filters.q), [filters.q]);
  useEffect(() => setField(filters.field), [filters.field]);
  const hasActive = JSON.stringify(filters) !== JSON.stringify(DEFAULT_SCHOLARSHIP_FILTERS);

  return (
    <div className="rounded-2xl border border-surface-border bg-white p-5 shadow-card sm:p-6 lg:p-7">
      <form
        className="space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          onChange({ q: q.trim(), field: field.trim() });
        }}
      >
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-12 lg:items-end">
          <div className="space-y-1.5 sm:col-span-2 lg:col-span-4">
            <label htmlFor="sch-q" className={label}>
              <Search className="h-3.5 w-3.5 text-brand-600" /> Search (understands related topics)
            </label>
            <input
              id="sch-q"
              value={q}
              maxLength={200}
              onChange={(e) => setQ(e.target.value)}
              placeholder="e.g. molecular biology PhD, climate policy, Fulbright"
              className={select}
            />
          </div>
          <div className="space-y-1.5 lg:col-span-3">
            <label htmlFor="sch-field" className={label}>
              <Sparkles className="h-3.5 w-3.5 text-brand-600" /> Academic field
            </label>
            <input
              id="sch-field"
              value={field}
              maxLength={120}
              onChange={(e) => setField(e.target.value)}
              placeholder="e.g. Zoology, Software Engineering"
              className={select}
            />
          </div>
          <div className="space-y-1.5 lg:col-span-2">
            <label htmlFor="sch-degree" className={label}>Degree level</label>
            <select id="sch-degree" value={filters.degree} onChange={(e) => onChange({ degree: e.target.value })} className={select}>
              <option value="">All levels</option>
              {Object.entries(LEVEL_LABELS).map(([v, l]) => (
                <option key={v} value={v}>{l}</option>
              ))}
            </select>
          </div>
          <div className="space-y-1.5 lg:col-span-1">
            <label htmlFor="sch-country" className={label}>Country</label>
            <select id="sch-country" value={filters.country} onChange={(e) => onChange({ country: e.target.value })} className={select}>
              <option value="">All</option>
              {options?.countries.map((c) => (
                <option key={c.value} value={c.value}>{c.value} ({c.count})</option>
              ))}
            </select>
          </div>
          <div className="lg:col-span-2">
            <Button type="submit" className="w-full gap-2 rounded-xl py-2.5 font-semibold">
              <Search className="h-4 w-4" /> Search
            </Button>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2 border-t border-surface-border/80 pt-3">
          <select aria-label="Funding" value={filters.funding} onChange={(e) => onChange({ funding: e.target.value })} className={chip}>
            <option value="">Any funding</option>
            {Object.entries(FUNDING_LABELS).map(([v, l]) => (
              <option key={v} value={v}>{l}</option>
            ))}
          </select>
          <select aria-label="Application status" value={filters.application_status} onChange={(e) => onChange({ application_status: e.target.value })} className={chip}>
            <option value="">Any application status</option>
            <option value="Open">Applications open</option>
            <option value="Upcoming">Opening soon</option>
            <option value="Closed">Current round closed</option>
            <option value="Unknown">Dates not published</option>
          </select>
          <select aria-label="Deadline" value={filters.deadline_within} onChange={(e) => onChange({ deadline_within: e.target.value as ScholarshipFilterState["deadline_within"] })} className={chip}>
            <option value="">Any deadline</option>
            <option value="30">Deadline within 30 days</option>
            <option value="60">Deadline within 60 days</option>
            <option value="90">Deadline within 90 days</option>
          </select>
          <select aria-label="Sort" value={filters.sort} onChange={(e) => onChange({ sort: e.target.value as ScholarshipFilterState["sort"] })} className={chip}>
            <option value="relevance">Sort: Relevance</option>
            <option value="funding">Sort: Funding</option>
            <option value="deadline">Sort: Nearest deadline</option>
            <option value="newest">Sort: Newest</option>
          </select>
          <button
            type="button"
            onClick={() => setMore((m) => !m)}
            className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-semibold text-brand-700 hover:bg-brand-50"
            aria-expanded={more}
          >
            <SlidersHorizontal className="h-3.5 w-3.5" /> {more ? "Fewer filters" : "More filters"}
          </button>
          <div className="ml-auto flex items-center gap-3">
            {hasActive && (
              <button type="button" onClick={onReset} className="inline-flex items-center gap-1 text-xs font-medium text-ink-subtle hover:text-danger">
                <RotateCcw className="h-3.5 w-3.5" /> Clear
              </button>
            )}
            <span className="text-xs font-semibold text-ink-muted">
              {total} {total === 1 ? "scholarship" : "scholarships"}
              {searchMethod && (filters.q || filters.field) ? " · semantic search" : ""}
            </span>
          </div>
        </div>

        {more && (
          <div className="grid grid-cols-2 gap-2 rounded-xl bg-page p-3 sm:grid-cols-3 lg:grid-cols-6">
            <select aria-label="Provider" value={filters.provider} onChange={(e) => onChange({ provider: e.target.value })} className={chip}>
              <option value="">Any provider</option>
              {options?.providers.map((p) => (
                <option key={p.value} value={p.value}>{p.value} ({p.count})</option>
              ))}
            </select>
            <select aria-label="University" value={filters.university} onChange={(e) => onChange({ university: e.target.value })} className={chip}>
              <option value="">Any university</option>
              {options?.universities.map((u) => (
                <option key={u.value} value={u.value}>{u.value}</option>
              ))}
            </select>
            <select aria-label="My CGPA" value={filters.max_min_cgpa} onChange={(e) => onChange({ max_min_cgpa: e.target.value })} className={chip}>
              <option value="">Any CGPA requirement</option>
              {["2.5", "2.8", "3.0", "3.3", "3.5"].map((c) => (
                <option key={c} value={c}>Min CGPA ≤ {c}</option>
              ))}
            </select>
            <select aria-label="IELTS" value={filters.ielts} onChange={(e) => onChange({ ielts: e.target.value as ScholarshipFilterState["ielts"] })} className={chip}>
              <option value="">IELTS: any</option>
              <option value="required">IELTS score published</option>
              <option value="not_required">No IELTS minimum published</option>
            </select>
            <select aria-label="Province" value={filters.province} onChange={(e) => onChange({ province: e.target.value })} className={chip}>
              <option value="">Any province / domicile</option>
              {PROVINCES.map((p) => (
                <option key={p} value={p}>Open to {p}</option>
              ))}
            </select>
            <select aria-label="Programme type" value={filters.program_type} onChange={(e) => onChange({ program_type: e.target.value as ScholarshipFilterState["program_type"] })} className={chip}>
              <option value="">Research or coursework</option>
              <option value="research">Research-based</option>
              <option value="coursework">Coursework</option>
            </select>
            <label className="col-span-2 inline-flex items-center gap-1.5 text-xs text-ink-muted">
              <input type="checkbox" checked={filters.show_expired} onChange={(e) => onChange({ show_expired: e.target.checked })} />
              Include discontinued programmes
            </label>
          </div>
        )}
      </form>
    </div>
  );
}
