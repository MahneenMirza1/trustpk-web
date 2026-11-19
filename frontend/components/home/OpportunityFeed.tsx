"use client";

import Link from "next/link";
import { useState } from "react";
import { AlertCircle, Briefcase, GraduationCap, Landmark, MapPin, RefreshCw } from "lucide-react";
import type { HomeData } from "@/hooks/useHomeData";
import { FUNDING_LABELS } from "@/types/scholarship";
import { DaysPill, HomeSectionHeader, Panel, SkeletonRows, daysUntil, formatDate } from "./parts";

type Tab = "jobs" | "scholarships" | "schemes";

type Row = { key: string; href: string; title: string; meta: string; days: number | null; note?: string };

const TABS: { id: Tab; label: string; Icon: typeof Briefcase; all: string }[] = [
  { id: "jobs", label: "Jobs", Icon: Briefcase, all: "/jobs" },
  { id: "scholarships", label: "Scholarships", Icon: GraduationCap, all: "/scholarships" },
  { id: "schemes", label: "Schemes", Icon: Landmark, all: "/schemes" },
];

export function OpportunityFeed({ data, loading, reload }: { data: HomeData; loading: boolean; reload: () => void }) {
  const [tab, setTab] = useState<Tab>("jobs");

  let rows: Row[] = [];
  let error = false;
  let caption = "";

  if (tab === "jobs") {
    error = data.jobs.error;
    caption = "Open vacancies, soonest deadline first";
    rows = (data.jobs.data?.latest ?? []).map((j) => ({
      key: `j${j.id}`,
      href: `/jobs/${j.id}`,
      title: j.title,
      meta: `${j.organization} · ${j.province}`,
      days: daysUntil(j.application_deadline),
      note: j.deadline_str ? `Closes ${j.deadline_str}` : undefined,
    }));
  } else if (tab === "scholarships") {
    error = data.scholarships.error;
    const s = data.scholarships.data;
    const upcoming = s?.upcoming_deadlines ?? [];
    const list = upcoming.length ? upcoming : s?.recently_added ?? [];
    caption = upcoming.length ? "Verified deadlines coming up" : "Recently added";
    rows = list.map((x) => ({
      key: `s${x.id}`,
      href: `/scholarships/${x.slug}`,
      title: x.name,
      meta: `${x.provider} · ${x.country} · ${FUNDING_LABELS[x.funding_type]}`,
      days: x.days_remaining,
      note: x.deadline ? `Closes ${formatDate(x.deadline)}` : x.window_note ?? undefined,
    }));
  } else {
    error = data.schemes.error;
    caption = "Programmes accepting applications";
    rows = (data.schemes.data?.openItems ?? []).map((x) => ({
      key: `g${x.id}`,
      href: `/schemes/${x.slug}`,
      title: x.name,
      meta: `${x.region} · ${x.category}`,
      days: x.days_remaining,
      note: x.closing_date ? `Closes ${formatDate(x.closing_date)}` : "Open, no fixed closing date",
    }));
  }

  const active = TABS.find((t) => t.id === tab)!;

  return (
    <section aria-labelledby="feed-heading" className="min-w-0">
      <HomeSectionHeader id="feed-heading" title="Latest opportunities" action={{ href: active.all, label: `All ${active.label.toLowerCase()}` }} />
      <Panel className="mt-4 overflow-hidden">
        <div className="flex items-center justify-between gap-3 border-b border-surface-border px-3 py-2">
          <div role="tablist" aria-label="Opportunity type" className="scrollbar-none flex min-w-0 gap-1 overflow-x-auto">
            {TABS.map(({ id, label, Icon }) => (
              <button
                key={id}
                id={`feed-tab-${id}`}
                role="tab"
                type="button"
                aria-selected={tab === id}
                aria-controls="feed-panel"
                onClick={() => setTab(id)}
                className={`inline-flex shrink-0 items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-sm font-semibold transition sm:px-3 ${
                  tab === id ? "bg-navy text-white shadow-soft" : "text-ink-muted hover:bg-page hover:text-navy"
                }`}
              >
                <Icon className="h-4 w-4" aria-hidden />
                {label}
              </button>
            ))}
          </div>
          <span className="hidden text-xs text-ink-subtle md:block">{caption}</span>
        </div>

        <div id="feed-panel" role="tabpanel" aria-labelledby={`feed-tab-${tab}`}>
          {loading ? (
            <SkeletonRows rows={5} />
          ) : error ? (
            <div className="flex items-center justify-between gap-3 px-4 py-6 text-sm text-danger">
              <span className="inline-flex items-center gap-2">
                <AlertCircle className="h-4 w-4" aria-hidden /> Couldn&apos;t load {active.label.toLowerCase()} right now.
              </span>
              <button type="button" onClick={reload} className="inline-flex items-center gap-1 font-semibold underline">
                <RefreshCw className="h-3.5 w-3.5" aria-hidden /> Retry
              </button>
            </div>
          ) : rows.length === 0 ? (
            <p className="px-4 py-6 text-sm text-ink-muted">
              Nothing to show yet.{" "}
              <Link href={active.all} className="font-semibold text-brand-700 hover:underline">
                Browse {active.label.toLowerCase()}
              </Link>
            </p>
          ) : (
            <ul className="divide-y divide-surface-border/70">
              {rows.map((r) => (
                <li key={r.key}>
                  <Link href={r.href} className="group flex items-center gap-3 px-4 py-3 transition hover:bg-page/70">
                    <span className="min-w-0 flex-1">
                      <span className="line-clamp-1 text-sm font-semibold text-navy group-hover:text-brand-700">{r.title}</span>
                      <span className="mt-0.5 flex items-center gap-1 text-xs text-ink-muted">
                        <MapPin className="h-3 w-3 shrink-0" aria-hidden />
                        <span className="line-clamp-1">{r.meta}</span>
                      </span>
                    </span>
                    <span className="flex shrink-0 flex-col items-end gap-1">
                      <DaysPill days={r.days} />
                      {r.note ? <span className="hidden text-[11px] text-ink-subtle sm:block">{r.note}</span> : null}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      </Panel>
    </section>
  );
}
