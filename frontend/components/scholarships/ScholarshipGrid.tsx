"use client";

import { ChevronLeft, ChevronRight, RefreshCw, SearchX } from "lucide-react";
import { Button } from "@/components/common/Button";
import type { ScholarshipListItem } from "@/types/scholarship";
import { ScholarshipCard } from "./ScholarshipCard";

type Props = {
  items: ScholarshipListItem[];
  total: number;
  page: number;
  totalPages: number;
  onPageChange: (p: number) => void;
  isSaved: (id: number) => boolean;
  onToggleSaved: (s: ScholarshipListItem) => void;
};

export function ScholarshipGrid({ items, total, page, totalPages, onPageChange, isSaved, onToggleSaved }: Props) {
  return (
    <div className="space-y-8">
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {items.map((s) => (
          <ScholarshipCard key={s.id} scholarship={s} saved={isSaved(s.id)} onToggleSaved={onToggleSaved} />
        ))}
      </div>
      {totalPages > 1 && (
        <nav aria-label="Scholarships pagination" className="flex flex-wrap items-center justify-between gap-3 border-t border-surface-border pt-6">
          <p className="text-xs text-ink-muted">
            Page <strong className="text-navy">{page}</strong> of <strong className="text-navy">{totalPages}</strong> ({total} scholarships)
          </p>
          <div className="flex gap-1.5">
            <Button type="button" variant="outline" size="sm" disabled={page <= 1} onClick={() => onPageChange(page - 1)} className="gap-1">
              <ChevronLeft className="h-4 w-4" /> Previous
            </Button>
            <Button type="button" variant="outline" size="sm" disabled={page >= totalPages} onClick={() => onPageChange(page + 1)} className="gap-1">
              Next <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </nav>
      )}
    </div>
  );
}

export function ScholarshipsLoading({ label = "Searching verified scholarships..." }: { label?: string }) {
  return (
    <div className="space-y-6" aria-busy="true">
      <div className="flex items-center justify-center gap-2.5 rounded-2xl border border-brand-200/80 bg-brand-50/60 p-4 text-sm font-semibold text-brand-800 shadow-sm animate-pulse">
        <RefreshCw className="h-4 w-4 animate-spin text-brand-600" /> {label}
      </div>
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {[1, 2, 3, 4, 5, 6].map((i) => (
          <div key={i} className="space-y-3 rounded-2xl border border-surface-border bg-white p-5 shadow-soft animate-pulse">
            <div className="h-4 w-24 rounded bg-slate-200" />
            <div className="h-6 w-3/4 rounded bg-slate-200" />
            <div className="h-4 w-1/2 rounded bg-slate-100" />
            <div className="h-10 w-full rounded bg-slate-100" />
            <div className="h-8 w-24 rounded-lg bg-slate-200" />
          </div>
        ))}
      </div>
    </div>
  );
}

export function ScholarshipsEmpty({ title, text, onReset }: { title: string; text: string; onReset?: () => void }) {
  return (
    <div className="mx-auto max-w-xl rounded-3xl border border-surface-border bg-white p-8 text-center shadow-card sm:p-12">
      <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
        <SearchX className="h-7 w-7" />
      </div>
      <h2 className="mt-4 text-xl font-bold text-navy">{title}</h2>
      <p className="mt-2 text-sm text-ink-muted">{text}</p>
      {onReset && (
        <div className="mt-6">
          <Button type="button" onClick={onReset}>Show all scholarships</Button>
        </div>
      )}
    </div>
  );
}
