"use client";

import { ChevronLeft, ChevronRight, RefreshCw, SearchX } from "lucide-react";
import { Button } from "@/components/common/Button";
import type { SchemeListItem } from "@/types/scheme";
import { SchemeCard } from "./SchemeCard";

type SchemesGridProps = {
  schemes: SchemeListItem[];
  total: number;
  page: number;
  totalPages: number;
  onPageChange: (page: number) => void;
  isBookmarked: (id: number) => boolean;
  onToggleBookmark: (id: number) => void;
};

export function SchemesGrid({
  schemes,
  total,
  page,
  totalPages,
  onPageChange,
  isBookmarked,
  onToggleBookmark,
}: SchemesGridProps) {
  return (
    <div className="space-y-8">
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {schemes.map((s) => (
          <SchemeCard key={s.id} scheme={s} bookmarked={isBookmarked(s.id)} onToggleBookmark={onToggleBookmark} />
        ))}
      </div>

      {totalPages > 1 && (
        <nav
          aria-label="Schemes pagination"
          className="flex flex-wrap items-center justify-between gap-3 border-t border-surface-border pt-6"
        >
          <div className="text-xs text-ink-muted">
            Page <strong className="text-navy">{page}</strong> of <strong className="text-navy">{totalPages}</strong> (
            {total} schemes)
          </div>
          <div className="flex items-center gap-1.5">
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={page <= 1}
              onClick={() => onPageChange(page - 1)}
              className="gap-1"
            >
              <ChevronLeft className="h-4 w-4" /> Previous
            </Button>
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={page >= totalPages}
              onClick={() => onPageChange(page + 1)}
              className="gap-1"
            >
              Next <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </nav>
      )}
    </div>
  );
}

export function SchemesLoadingState() {
  return (
    <div className="space-y-6" aria-busy="true">
      <div className="flex items-center justify-center gap-2.5 rounded-2xl border border-brand-200/80 bg-brand-50/60 p-4 text-sm font-semibold text-brand-800 shadow-sm animate-pulse">
        <RefreshCw className="h-4 w-4 animate-spin text-brand-600" />
        Loading verified government schemes...
      </div>
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {[1, 2, 3, 4, 5, 6].map((i) => (
          <div key={i} className="space-y-3 rounded-2xl border border-surface-border bg-white p-5 shadow-soft animate-pulse">
            <div className="flex justify-between">
              <div className="h-5 w-28 rounded-md bg-slate-200" />
              <div className="h-5 w-5 rounded bg-slate-200" />
            </div>
            <div className="h-6 w-3/4 rounded bg-slate-200" />
            <div className="h-4 w-1/2 rounded bg-slate-100" />
            <div className="h-12 w-full rounded bg-slate-100" />
            <div className="flex gap-2">
              <div className="h-5 w-24 rounded-full bg-slate-100" />
              <div className="h-5 w-28 rounded-full bg-slate-100" />
            </div>
            <div className="flex justify-between pt-2">
              <div className="h-4 w-24 rounded bg-slate-100" />
              <div className="h-8 w-20 rounded-lg bg-slate-200" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function SchemesEmptyState({
  bookmarkedOnly,
  onReset,
}: {
  bookmarkedOnly: boolean;
  onReset: () => void;
}) {
  return (
    <div className="mx-auto max-w-xl rounded-3xl border border-surface-border bg-white p-8 text-center shadow-card sm:p-12">
      <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
        <SearchX className="h-7 w-7" />
      </div>
      <h2 className="mt-4 text-xl font-bold text-navy">
        {bookmarkedOnly ? "No saved schemes yet" : "No schemes match these filters"}
      </h2>
      <p className="mt-2 text-sm text-ink-muted">
        {bookmarkedOnly
          ? "Tap the bookmark icon on any scheme to save it here. Saved schemes stay on this device only."
          : "Try a different region or category. Some regions have few verified provincial schemes yet — federal schemes still apply to every citizen."}
      </p>
      <div className="mt-6">
        <Button type="button" onClick={onReset}>
          Show All Schemes
        </Button>
      </div>
    </div>
  );
}
