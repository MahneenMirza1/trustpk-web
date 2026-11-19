"use client";

import Link from "next/link";
import { ArrowRight, Bookmark, Building2, CheckCircle2, Layers, MapPin } from "lucide-react";
import { Button } from "@/components/common/Button";
import type { EligibilityOverall, SchemeListItem } from "@/types/scheme";
import {
  ApplicationStatusBadge,
  DeadlineCountdown,
  EligibilityBadge,
  ProgramStatusBadge,
  formatVerifiedDate,
} from "./SchemeStatusBadges";

type SchemeCardProps = {
  scheme: SchemeListItem;
  bookmarked: boolean;
  onToggleBookmark: (id: number) => void;
  eligibility?: EligibilityOverall;
};

export function SchemeCard({ scheme, bookmarked, onToggleBookmark, eligibility }: SchemeCardProps) {
  const inactive = scheme.program_status === "Expired" || scheme.program_status === "Suspended";
  const closingSoon = scheme.deadline_state === "closing_soon";
  const verified = formatVerifiedDate(scheme.last_verified_at);
  const regionLabel =
    scheme.region === "Federal"
      ? "Federal · All Pakistan"
      : scheme.districts?.length
      ? `${scheme.region} · ${scheme.districts.length} districts`
      : scheme.region;

  return (
    <article
      className={[
        "group relative flex flex-col justify-between rounded-2xl border bg-white p-5 shadow-soft transition-all duration-200 hover:-translate-y-0.5 hover:shadow-card sm:p-6",
        closingSoon
          ? "border-amber-300/80 bg-gradient-to-b from-amber-50/20 via-white to-white"
          : inactive
          ? "border-surface-border bg-slate-50/50 opacity-80"
          : "border-surface-border hover:border-brand-300",
      ].join(" ")}
    >
      <div className="space-y-3.5">
        <div className="flex items-start justify-between gap-2">
          <span className="inline-flex items-center gap-1 rounded-md bg-brand-50 px-2.5 py-1 text-xs font-semibold text-brand-700">
            <Layers className="h-3 w-3" />
            {scheme.category}
          </span>
          <button
            type="button"
            onClick={() => onToggleBookmark(scheme.id)}
            aria-label={bookmarked ? `Remove ${scheme.name} from saved` : `Save ${scheme.name}`}
            aria-pressed={bookmarked}
            className="rounded-lg p-1.5 text-ink-subtle transition hover:bg-brand-50 hover:text-brand-700 focus:outline-none focus:ring-2 focus:ring-brand-300"
          >
            <Bookmark className={`h-4 w-4 ${bookmarked ? "fill-brand-600 text-brand-600" : ""}`} />
          </button>
        </div>

        <div>
          <h2 className="text-lg font-bold leading-snug text-navy transition-colors group-hover:text-brand-600">
            <Link href={`/schemes/${scheme.slug}`} className="focus:outline-none focus:underline">
              {scheme.name}
            </Link>
          </h2>
          <div className="mt-1.5 flex items-center gap-1.5 text-xs text-ink-muted sm:text-sm">
            <Building2 className="h-3.5 w-3.5 shrink-0 text-ink-subtle" />
            <span className="line-clamp-1">{scheme.department}</span>
          </div>
        </div>

        <p className="line-clamp-3 text-sm leading-relaxed text-ink-muted">{scheme.short_description}</p>

        <div className="flex flex-wrap gap-1.5">
          <ProgramStatusBadge status={scheme.program_status} />
          <ApplicationStatusBadge status={scheme.application_status} />
          {eligibility && <EligibilityBadge overall={eligibility} />}
          {scheme.is_demo && (
            <span className="inline-flex items-center rounded-full border border-warning/30 bg-warning-soft px-2.5 py-0.5 text-xs font-semibold text-amber-700">
              Demo data
            </span>
          )}
        </div>

        <div className="space-y-1.5 border-y border-surface-border/70 py-3 text-xs">
          <div className="flex items-center gap-1.5 text-ink">
            <MapPin className="h-3.5 w-3.5 shrink-0 text-brand-500" />
            <span className="truncate font-medium">{regionLabel}</span>
          </div>
          <DeadlineCountdown
            closingDate={scheme.closing_date}
            daysRemaining={scheme.days_remaining}
            state={scheme.deadline_state}
          />
        </div>
      </div>

      <div className="mt-4 flex items-center justify-between gap-3 pt-1">
        <div className="inline-flex min-w-0 items-center gap-1.5 text-xs font-medium text-ink-muted">
          <CheckCircle2 className={`h-3.5 w-3.5 shrink-0 ${verified ? "text-success" : "text-ink-subtle"}`} />
          <span className="truncate">{verified ? `Verified ${verified}` : "Awaiting verification"}</span>
        </div>
        <Button
          href={`/schemes/${scheme.slug}`}
          variant={closingSoon ? "primary" : "outline"}
          size="sm"
          className="gap-1.5 text-xs font-semibold"
        >
          Details
          <ArrowRight className="h-3.5 w-3.5" />
        </Button>
      </div>
    </article>
  );
}
