"use client";

import Link from "next/link";
import { Trash2 } from "lucide-react";
import { daysUntil, type TrackedEntry } from "@/hooks/useScholarshipTracker";
import type { TrackingStatus } from "@/types/scholarship";
import { TRACKING_STATUSES } from "@/types/scholarship";

type Props = {
  tracked: Record<string, TrackedEntry>;
  onMove: (id: number, status: TrackingStatus) => void;
  onRemove: (id: number) => void;
};

const COLUMN_STYLE: Record<TrackingStatus, string> = {
  Interested: "border-surface-border",
  Planning: "border-brand-200",
  Applying: "border-amber-200",
  Submitted: "border-success/30",
};

export function TrackerBoard({ tracked, onMove, onRemove }: Props) {
  const entries = Object.entries(tracked);
  if (entries.length === 0) {
    return (
      <p className="rounded-2xl border border-dashed border-surface-border bg-white p-8 text-center text-sm text-ink-muted">
        Save scholarships with the bookmark icon to track your applications here.
      </p>
    );
  }
  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
      {TRACKING_STATUSES.map((status) => {
        const col = entries.filter(([, t]) => t.status === status);
        return (
          <section key={status} className={`rounded-2xl border-2 bg-white p-4 shadow-soft ${COLUMN_STYLE[status]}`}>
            <h3 className="flex items-center justify-between font-bold text-navy">
              {status} <span className="text-xs font-semibold text-ink-muted">{col.length}</span>
            </h3>
            <ul className="mt-3 space-y-2">
              {col.map(([id, t]) => {
                const left = t.deadline ? daysUntil(t.deadline) : null;
                return (
                  <li key={id} className="rounded-xl border border-surface-border bg-page/60 p-3 text-sm">
                    <Link href={`/scholarships/${t.slug}`} className="font-semibold leading-snug text-navy hover:text-brand-600">
                      {t.name}
                    </Link>
                    <p className={`mt-1 text-xs ${left !== null && left >= 0 && left <= 7 ? "font-semibold text-amber-700" : "text-ink-muted"}`}>
                      {t.deadline
                        ? left !== null && left < 0 ? `Deadline passed (${t.deadline})` : `Deadline ${t.deadline} · ${left} days`
                        : "No published deadline"}
                    </p>
                    <div className="mt-2 flex items-center gap-1.5">
                      <select aria-label={`Status for ${t.name}`} value={t.status}
                        onChange={(e) => onMove(Number(id), e.target.value as TrackingStatus)}
                        className="flex-1 rounded-lg border border-surface-border bg-white px-2 py-1 text-xs">
                        {TRACKING_STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
                      </select>
                      <button type="button" onClick={() => onRemove(Number(id))} aria-label={`Remove ${t.name}`}
                        className="rounded-lg p-1 text-ink-subtle hover:bg-danger-soft hover:text-danger">
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </li>
                );
              })}
            </ul>
          </section>
        );
      })}
    </div>
  );
}
