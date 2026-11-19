import Link from "next/link";
import { ArrowRight } from "lucide-react";
import type { ReactNode } from "react";

/** Compact section header used across the homepage. */
export function HomeSectionHeader({
  title,
  description,
  action,
  id,
}: {
  title: string;
  description?: string;
  action?: { href: string; label: string };
  id?: string;
}) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-2">
      <div>
        <h2 id={id} className="text-xl font-semibold tracking-tight text-navy sm:text-2xl">
          {title}
        </h2>
        {description ? <p className="mt-1 text-sm text-ink-muted">{description}</p> : null}
      </div>
      {action ? (
        <Link
          href={action.href}
          className="group inline-flex items-center gap-1 text-sm font-semibold text-brand-700 hover:text-brand-800"
        >
          {action.label}
          <ArrowRight className="h-4 w-4 transition group-hover:translate-x-0.5" aria-hidden />
        </Link>
      ) : null}
    </div>
  );
}

export function Panel({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <div className={`rounded-2xl border border-surface-border bg-white shadow-soft ${className}`}>{children}</div>
  );
}

export function SkeletonRows({ rows = 4 }: { rows?: number }) {
  return (
    <ul className="divide-y divide-surface-border/70" aria-busy="true" aria-label="Loading">
      {Array.from({ length: rows }).map((_, i) => (
        <li key={i} className="flex items-center gap-3 px-4 py-3">
          <div className="h-4 flex-1 animate-pulse rounded bg-page" />
          <div className="h-4 w-16 animate-pulse rounded bg-page" />
        </li>
      ))}
    </ul>
  );
}

/** Days until an ISO date (local midnight), or null. */
export function daysUntil(iso: string | null | undefined): number | null {
  if (!iso) return null;
  const target = new Date(`${iso.slice(0, 10)}T00:00:00`);
  if (Number.isNaN(target.getTime())) return null;
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  return Math.round((target.getTime() - today.getTime()) / 86_400_000);
}

export function DaysPill({ days }: { days: number | null }) {
  if (days === null || days < 0) return null;
  const tone =
    days <= 3
      ? "border-danger/15 bg-danger-soft text-danger"
      : days <= 14
        ? "border-warning/20 bg-warning-soft text-amber-700"
        : "border-brand-100 bg-brand-50 text-brand-700";
  return (
    <span className={`inline-flex shrink-0 items-center rounded-full border px-2 py-0.5 text-xs font-semibold ${tone}`}>
      {days === 0 ? "Today" : days === 1 ? "1 day left" : `${days} days left`}
    </span>
  );
}

export function formatCount(n: number | null | undefined) {
  return typeof n === "number" ? n.toLocaleString("en-PK") : "—";
}

/** "2027-01-06" → "6 Jan 2027"; returns the input unchanged if it isn't an ISO date. */
export function formatDate(iso: string): string {
  if (!/^\d{4}-\d{2}-\d{2}/.test(iso)) return iso;
  const d = new Date(`${iso.slice(0, 10)}T00:00:00`);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}
