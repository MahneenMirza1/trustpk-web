"use client";

import { Info, ShieldCheck, Sparkles, UserRound } from "lucide-react";
import { Button } from "@/components/common/Button";
import { formatVerifiedDate } from "./SchemeStatusBadges";

type SchemesHeaderProps = {
  totalActive: number;
  lastVerifiedAt: string | null;
  hasProfile: boolean;
  onOpenProfile: () => void;
};

export function SchemesHeader({ totalActive, lastVerifiedAt, hasProfile, onOpenProfile }: SchemesHeaderProps) {
  const verified = formatVerifiedDate(lastVerifiedAt);
  return (
    <div className="relative overflow-hidden rounded-3xl border border-surface-border bg-gradient-to-br from-brand-50/80 via-white to-white p-6 shadow-soft sm:p-8 lg:p-10">
      <div className="pointer-events-none absolute -right-20 -top-20 h-64 w-64 rounded-full bg-brand-200/40 blur-3xl" />

      <div className="relative max-w-3xl">
        <div className="inline-flex items-center gap-2 rounded-full border border-brand-200/80 bg-white/90 px-3.5 py-1 text-xs font-semibold text-brand-800 shadow-sm backdrop-blur-sm">
          <ShieldCheck className="h-4 w-4 text-brand-600" />
          Official Government Sources Only
        </div>

        <h1 className="mt-4 text-3xl font-black tracking-tight text-navy sm:text-4xl lg:text-5xl">
          Government Schemes
        </h1>

        <p className="mt-3 text-base leading-relaxed text-ink-muted sm:text-lg">
          Federal and provincial welfare, education, health, housing, loan and agriculture schemes — with transparent
          eligibility checks and links straight to official portals.{" "}
          {totalActive > 0 && (
            <span className="font-semibold text-brand-700">({totalActive} verified active schemes)</span>
          )}
        </p>

        <div className="mt-5 flex flex-wrap items-center gap-3">
          <Button
            type="button"
            variant={hasProfile ? "outline" : "primary"}
            size="sm"
            onClick={onOpenProfile}
            className={hasProfile ? "gap-2 border-brand-200 bg-white text-brand-800 hover:bg-brand-50" : "gap-2"}
          >
            {hasProfile ? <UserRound className="h-4 w-4 text-brand-600" /> : <Sparkles className="h-4 w-4" />}
            {hasProfile ? "Edit My Eligibility Profile" : "Find Schemes For Me"}
          </Button>
          {verified && <span className="text-xs text-ink-muted">Last verified against official portals: {verified}</span>}
        </div>
      </div>

      <div className="relative mt-6 flex items-start gap-3 rounded-2xl border border-brand-200/60 bg-white/90 p-4 text-xs leading-relaxed text-ink shadow-sm sm:text-sm">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
        <div className="space-y-1">
          <p className="font-semibold text-navy">How TrustPK verifies schemes</p>
          <p className="text-ink-muted">
            Every scheme links to a government or statutory portal. Details are only shown when we could read them on the
            official page; otherwise the scheme is marked <strong>Verification Pending</strong>. Official pages are
            re-checked weekly, and a closed application window never means the programme itself has ended. Always confirm on
            the official portal before applying.
          </p>
        </div>
      </div>
    </div>
  );
}
