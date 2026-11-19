"use client";

import Link from "next/link";
import { BellRing, X } from "lucide-react";
import type { DeadlineAlert } from "@/hooks/useScholarshipTracker";
import { REMINDER_OPTIONS } from "@/types/scholarship";

type Props = {
  alerts: DeadlineAlert[];
  reminders: number[];
  onDismiss: (key: string) => void;
  onRemindersChange: (days: number[]) => void;
};

export function DeadlineAlerts({ alerts, reminders, onDismiss, onRemindersChange }: Props) {
  return (
    <section aria-live="polite" className="rounded-2xl border border-surface-border bg-white p-5 shadow-card">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="flex items-center gap-2 font-bold text-navy">
          <BellRing className="h-5 w-5 text-brand-600" /> Deadline alerts
          {alerts.length > 0 && <span className="rounded-full bg-danger px-2 text-xs text-white">{alerts.length}</span>}
        </h2>
        <div className="flex flex-wrap items-center gap-1.5 text-xs text-ink-muted">
          Remind me
          {REMINDER_OPTIONS.map((d) => {
            const on = reminders.includes(d);
            return (
              <button key={d} type="button" aria-pressed={on}
                onClick={() => onRemindersChange(on ? reminders.filter((x) => x !== d) : [...reminders, d])}
                className={`rounded-full border px-2.5 py-0.5 font-semibold transition ${on ? "border-brand-400 bg-brand-50 text-brand-700" : "border-surface-border hover:border-brand-300"}`}>
                {d}d
              </button>
            );
          })}
          before deadlines
        </div>
      </div>
      {alerts.length === 0 ? (
        <p className="mt-3 text-sm text-ink-muted">
          No alerts. Save scholarships with a published deadline to get reminders here (in-app only; saved on this device).
        </p>
      ) : (
        <ul className="mt-3 space-y-2">
          {alerts.map((a) => (
            <li key={a.key} className={`flex items-center justify-between gap-3 rounded-xl border p-3 text-sm ${a.daysLeft <= 7 ? "border-amber-200 bg-amber-50" : "border-brand-100 bg-brand-50/50"}`}>
              <span>
                <Link href={`/scholarships/${a.slug}`} className="font-semibold text-navy hover:text-brand-600">{a.name}</Link>{" "}
                closes {a.daysLeft === 0 ? "today" : `in ${a.daysLeft} day${a.daysLeft === 1 ? "" : "s"}`} ({a.deadline}).
              </span>
              <button type="button" onClick={() => onDismiss(a.key)} aria-label="Dismiss alert" className="rounded-lg p-1 text-ink-subtle hover:bg-white hover:text-navy">
                <X className="h-4 w-4" />
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
