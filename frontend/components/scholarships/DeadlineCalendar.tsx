"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { Button } from "@/components/common/Button";
import { getScholarshipCalendar } from "@/services/scholarshipsApi";
import type { ScholarshipListItem } from "@/types/scholarship";

const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

type Event = { s: ScholarshipListItem; kind: "deadline" | "opens" };

export function DeadlineCalendar({ savedIds }: { savedIds: number[] }) {
  const [month, setMonth] = useState(() => new Date(new Date().getFullYear(), new Date().getMonth(), 1));
  const [items, setItems] = useState<ScholarshipListItem[]>([]);
  const [onlySaved, setOnlySaved] = useState(false);
  const [error, setError] = useState(false);

  useEffect(() => {
    const start = new Date(month.getFullYear(), month.getMonth(), 1);
    const end = new Date(month.getFullYear(), month.getMonth() + 1, 0);
    setError(false);
    getScholarshipCalendar(iso(start), iso(end)).then(setItems).catch(() => setError(true));
  }, [month]);

  const events = useMemo(() => {
    const map: Record<string, Event[]> = {};
    for (const s of items) {
      if (onlySaved && !savedIds.includes(s.id)) continue;
      if (s.deadline) (map[s.deadline] ??= []).push({ s, kind: "deadline" });
      if (s.opening_date) (map[s.opening_date] ??= []).push({ s, kind: "opens" });
    }
    return map;
  }, [items, onlySaved, savedIds]);

  const firstWeekday = (month.getDay() + 6) % 7; // Monday-first
  const daysInMonth = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
  const cells = Array.from({ length: Math.ceil((firstWeekday + daysInMonth) / 7) * 7 }, (_, i) => i - firstWeekday + 1);
  const today = iso(new Date());

  return (
    <section className="rounded-2xl border border-surface-border bg-white p-5 shadow-card">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-bold text-navy">
          {month.toLocaleDateString("en-PK", { month: "long", year: "numeric" })}
        </h2>
        <div className="flex items-center gap-2">
          <label className="inline-flex items-center gap-1.5 text-xs text-ink-muted">
            <input type="checkbox" checked={onlySaved} onChange={(e) => setOnlySaved(e.target.checked)} /> Saved only
          </label>
          <Button type="button" variant="outline" size="sm" aria-label="Previous month" onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() - 1, 1))}>
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <Button type="button" variant="outline" size="sm" aria-label="Next month" onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() + 1, 1))}>
            <ChevronRight className="h-4 w-4" />
          </Button>
        </div>
      </div>
      {error && <p className="mt-3 text-sm text-danger">Could not load calendar data.</p>}
      <div className="mt-4 grid grid-cols-7 gap-1 text-center text-[11px] font-semibold uppercase text-ink-muted">
        {WEEKDAYS.map((d) => <div key={d}>{d}</div>)}
      </div>
      <div className="mt-1 grid grid-cols-7 gap-1">
        {cells.map((day, i) => {
          if (day < 1 || day > daysInMonth) return <div key={i} className="min-h-[72px] rounded-lg bg-page/50" />;
          const key = iso(new Date(month.getFullYear(), month.getMonth(), day));
          const evs = events[key] ?? [];
          return (
            <div key={i} className={`min-h-[72px] rounded-lg border p-1 text-left ${key === today ? "border-brand-400 bg-brand-50/50" : "border-surface-border"}`}>
              <div className="text-[11px] font-bold text-ink-muted">{day}</div>
              <ul className="space-y-0.5">
                {evs.slice(0, 3).map(({ s, kind }) => (
                  <li key={`${s.id}-${kind}`}>
                    <Link href={`/scholarships/${s.slug}`} title={`${kind === "deadline" ? "Deadline" : "Opens"}: ${s.name}`}
                      className={`block truncate rounded px-1 text-[10px] font-semibold ${kind === "deadline" ? "bg-danger-soft text-danger" : "bg-success-soft text-success"} ${savedIds.includes(s.id) ? "ring-1 ring-brand-400" : ""}`}>
                      {kind === "deadline" ? "⏰" : "🟢"} {s.name}
                    </Link>
                  </li>
                ))}
                {evs.length > 3 && <li className="text-[10px] text-ink-subtle">+{evs.length - 3} more</li>}
              </ul>
            </div>
          );
        })}
      </div>
      <p className="mt-3 text-xs text-ink-subtle">⏰ verified deadline · 🟢 verified opening date · outlined = saved. Only officially published dates are shown.</p>
    </section>
  );
}
