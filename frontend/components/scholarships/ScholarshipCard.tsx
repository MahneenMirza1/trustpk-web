"use client";

import Link from "next/link";
import { ArrowRight, Bookmark, Building2, CheckCircle2, Globe2 } from "lucide-react";
import { Button } from "@/components/common/Button";
import { DeadlineCountdown, EligibilityBadge, formatVerifiedDate } from "@/components/schemes/SchemeStatusBadges";
import type { EligibilityOverall } from "@/types/scheme";
import type { ScholarshipListItem } from "@/types/scholarship";
import { FundingBadge, LevelChips, ScholarshipApplicationBadge, ScholarshipProgramBadge } from "./ScholarshipBadges";

type Props = {
  scholarship: ScholarshipListItem;
  saved: boolean;
  onToggleSaved: (s: ScholarshipListItem) => void;
  eligibility?: EligibilityOverall;
  reasons?: string[];
};

export function ScholarshipCard({ scholarship: s, saved, onToggleSaved, eligibility, reasons }: Props) {
  const closingSoon = s.deadline_state === "closing_soon";
  const verified = formatVerifiedDate(s.last_verified_at);
  return (
    <article
      className={[
        "group flex flex-col justify-between rounded-2xl border bg-white p-5 shadow-soft transition-all duration-200 hover:-translate-y-0.5 hover:shadow-card sm:p-6",
        closingSoon ? "border-amber-300/80 bg-gradient-to-b from-amber-50/20 via-white to-white"
          : s.program_status === "Expired" ? "border-surface-border bg-slate-50/50 opacity-80"
          : "border-surface-border hover:border-brand-300",
      ].join(" ")}
    >
      <div className="space-y-3">
        <div className="flex items-start justify-between gap-2">
          <LevelChips levels={s.degree_levels} />
          <button
            type="button"
            onClick={() => onToggleSaved(s)}
            aria-pressed={saved}
            aria-label={saved ? `Remove ${s.name} from saved` : `Save ${s.name}`}
            className="rounded-lg p-1.5 text-ink-subtle transition hover:bg-brand-50 hover:text-brand-700 focus:outline-none focus:ring-2 focus:ring-brand-300"
          >
            <Bookmark className={`h-4 w-4 ${saved ? "fill-brand-600 text-brand-600" : ""}`} />
          </button>
        </div>

        <div>
          <h2 className="text-lg font-bold leading-snug text-navy transition-colors group-hover:text-brand-600">
            <Link href={`/scholarships/${s.slug}`} className="focus:outline-none focus:underline">{s.name}</Link>
          </h2>
          <p className="mt-1 flex items-center gap-1.5 text-xs text-ink-muted sm:text-sm">
            <Building2 className="h-3.5 w-3.5 shrink-0 text-ink-subtle" />
            <span className="line-clamp-1">{s.provider}</span>
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5">
          <FundingBadge funding={s.funding_type} />
          <ScholarshipApplicationBadge status={s.application_status} />
          {s.program_status !== "Active" && <ScholarshipProgramBadge status={s.program_status} />}
          {eligibility && <EligibilityBadge overall={eligibility} />}
        </div>

        {reasons?.length ? (
          <ul className="space-y-1 rounded-xl bg-brand-50/60 p-3 text-xs text-brand-900">
            {reasons.slice(0, 3).map((r) => (
              <li key={r} className="flex gap-1.5">
                <span className={r.startsWith("Not met") ? "text-danger" : "text-success"}>{r.startsWith("Not met") ? "✗" : "✓"}</span>
                <span>{r}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="line-clamp-2 text-sm text-ink-muted">{s.description}</p>
        )}

        <div className="space-y-1.5 border-y border-surface-border/70 py-3 text-xs">
          <p className="flex items-center gap-1.5 font-medium text-ink">
            <Globe2 className="h-3.5 w-3.5 text-brand-500" />
            {s.country}
            {s.university ? ` · ${s.university}` : ""}
            {s.min_cgpa ? <span className="ml-auto text-ink-muted">Min CGPA {s.min_cgpa}</span> : null}
          </p>
          {s.deadline ? (
            <DeadlineCountdown closingDate={s.deadline} daysRemaining={s.days_remaining} state={s.deadline_state} />
          ) : (
            <p className="text-ink-subtle">{s.window_note ?? "No verified deadline published"}</p>
          )}
        </div>
      </div>

      <div className="mt-4 flex items-center justify-between gap-3">
        <span className="inline-flex min-w-0 items-center gap-1.5 text-xs text-ink-muted">
          <CheckCircle2 className={`h-3.5 w-3.5 shrink-0 ${verified ? "text-success" : "text-ink-subtle"}`} />
          <span className="truncate">{verified ? `Verified ${verified}` : "Awaiting verification"}</span>
        </span>
        <Button href={`/scholarships/${s.slug}`} variant={closingSoon ? "primary" : "outline"} size="sm" className="gap-1.5 text-xs font-semibold">
          Details <ArrowRight className="h-3.5 w-3.5" />
        </Button>
      </div>
    </article>
  );
}
