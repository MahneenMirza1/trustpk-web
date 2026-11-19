"use client";

import { Bookmark, CalendarClock, DoorOpen, GraduationCap, Info, ShieldCheck, Sparkles, Trophy, UserRound } from "lucide-react";
import { Button } from "@/components/common/Button";
import { formatVerifiedDate } from "@/components/schemes/SchemeStatusBadges";
import type { ScholarshipDashboardStats } from "@/types/scholarship";

type Props = {
  stats: ScholarshipDashboardStats | null;
  savedCount: number;
  matchCount: number | null;
  hasProfile: boolean;
  onOpenProfile: () => void;
};

export function ScholarshipsHeader({ stats, savedCount, matchCount, hasProfile, onOpenProfile }: Props) {
  const tiles = [
    { label: "Verified scholarships", value: stats?.total_verified, Icon: ShieldCheck },
    { label: "Matching your profile", value: hasProfile ? matchCount : null, Icon: Sparkles, hint: hasProfile ? undefined : "Add profile" },
    { label: "Fully funded", value: stats?.fully_funded, Icon: Trophy },
    { label: "Applications open", value: stats?.open_now, Icon: DoorOpen },
    { label: "Deadlines in 30 days", value: stats?.deadlines_next_30_days, Icon: CalendarClock },
    { label: "Saved", value: savedCount, Icon: Bookmark },
  ];
  const verified = formatVerifiedDate(stats?.last_verified_at ?? null);

  return (
    <div className="relative overflow-hidden rounded-3xl border border-surface-border bg-gradient-to-br from-brand-50/80 via-white to-white p-6 shadow-soft sm:p-8 lg:p-10">
      <div className="pointer-events-none absolute -right-20 -top-20 h-64 w-64 rounded-full bg-brand-200/40 blur-3xl" />
      <div className="relative max-w-3xl">
        <div className="inline-flex items-center gap-2 rounded-full border border-brand-200/80 bg-white/90 px-3.5 py-1 text-xs font-semibold text-brand-800 shadow-sm backdrop-blur-sm">
          <GraduationCap className="h-4 w-4 text-brand-600" />
          Official Providers Only · AI Semantic Matching
        </div>
        <h1 className="mt-4 text-3xl font-black tracking-tight text-navy sm:text-4xl lg:text-5xl">Scholarships</h1>
        <p className="mt-3 text-base leading-relaxed text-ink-muted sm:text-lg">
          National and international scholarships for Pakistani students — Bachelor&apos;s to Postdoc — matched to your field
          and profile, with transparent eligibility checks and official Apply links.
        </p>
        <div className="mt-5 flex flex-wrap items-center gap-3">
          <Button
            type="button"
            size="sm"
            variant={hasProfile ? "outline" : "primary"}
            onClick={onOpenProfile}
            className={hasProfile ? "gap-2 border-brand-200 bg-white text-brand-800 hover:bg-brand-50" : "gap-2"}
          >
            {hasProfile ? <UserRound className="h-4 w-4 text-brand-600" /> : <Sparkles className="h-4 w-4" />}
            {hasProfile ? "Edit My Academic Profile" : "Find Scholarships For Me"}
          </Button>
          {verified && <span className="text-xs text-ink-muted">Last verified against official sources: {verified}</span>}
        </div>
      </div>

      <div className="relative mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {tiles.map(({ label, value, Icon, hint }) => (
          <div key={label} className="rounded-2xl border border-surface-border bg-white/90 p-3.5 shadow-sm">
            <Icon className="h-4 w-4 text-brand-600" />
            <p className="mt-1.5 text-2xl font-black text-navy">{value ?? "—"}</p>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">{hint ?? label}</p>
          </div>
        ))}
      </div>

      <div className="relative mt-5 flex items-start gap-3 rounded-2xl border border-brand-200/60 bg-white/90 p-4 text-xs leading-relaxed text-ink-muted shadow-sm sm:text-sm">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
        <p>
          Only scholarships from official providers are listed. Details are shown only when read on the official page;
          otherwise a scholarship is marked <strong className="text-navy">Verification Pending</strong>. A closed application
          round is not the same as a discontinued programme. Matches are guidance — only the provider decides who is selected.
        </p>
      </div>
    </div>
  );
}
