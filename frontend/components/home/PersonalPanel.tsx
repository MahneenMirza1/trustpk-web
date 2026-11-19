"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Bell, Bookmark, GraduationCap, Landmark, Lock, Sparkles } from "lucide-react";
import { useBookmarks, useSchemeProfile } from "@/hooks/useSchemeStorage";
import { useScholarshipTracker } from "@/hooks/useScholarshipTracker";
import { getRecommendations } from "@/services/schemesApi";
import { getScholarshipMatches } from "@/services/scholarshipsApi";
import { DaysPill, Panel, SkeletonRows } from "./parts";

type Rec = { key: string; href: string; title: string; kind: "Scholarship" | "Scheme"; overall: string };

const OVERALL_TONE: Record<string, string> = {
  Eligible: "text-success",
  "Potentially Eligible": "text-brand-700",
  "Insufficient Information": "text-ink-muted",
};

/**
 * Device-local personal area: deadline reminders, saved items and profile-based recommendations.
 * Profiles never leave the browser except as the body of a matching request.
 */
export function PersonalPanel() {
  const tracker = useScholarshipTracker();
  const { profile: schemeProfile } = useSchemeProfile();
  const { bookmarkIds } = useBookmarks();
  const [mounted, setMounted] = useState(false);
  const [recs, setRecs] = useState<Rec[] | null>(null);
  const [recError, setRecError] = useState(false);

  useEffect(() => setMounted(true), []);

  const studentKey = tracker.profile ? JSON.stringify(tracker.profile) : "";
  const schemeKey = schemeProfile ? JSON.stringify(schemeProfile) : "";
  const hasProfile = Boolean(studentKey || schemeKey);

  useEffect(() => {
    if (!mounted || !hasProfile) return;
    let live = true;
    setRecs(null);
    setRecError(false);
    Promise.allSettled([
      studentKey ? getScholarshipMatches(JSON.parse(studentKey), 3) : Promise.resolve(null),
      schemeKey ? getRecommendations(JSON.parse(schemeKey), 3) : Promise.resolve(null),
    ]).then(([sch, sc]) => {
      if (!live) return;
      const out: Rec[] = [];
      if (sch.status === "fulfilled" && sch.value)
        sch.value.items
          .filter((m) => m.eligibility.overall !== "Not Eligible")
          .slice(0, 3)
          .forEach((m) =>
            out.push({ key: `s${m.scholarship.id}`, href: `/scholarships/${m.scholarship.slug}`, title: m.scholarship.name, kind: "Scholarship", overall: m.eligibility.overall }),
          );
      if (sc.status === "fulfilled" && sc.value)
        sc.value.items
          .filter((r) => r.eligibility.overall !== "Not Eligible")
          .slice(0, 3)
          .forEach((r) =>
            out.push({ key: `g${r.scheme.id}`, href: `/schemes/${r.scheme.slug}`, title: r.scheme.name, kind: "Scheme", overall: r.eligibility.overall }),
          );
      setRecError(sch.status === "rejected" || sc.status === "rejected");
      setRecs(out);
    });
    return () => {
      live = false;
    };
  }, [mounted, hasProfile, studentKey, schemeKey]);

  const saved = tracker.savedIds.length;
  const alerts = tracker.alerts.slice(0, 3);

  return (
    <section aria-labelledby="foryou-heading" className="min-w-0">
      <div className="flex flex-wrap items-end justify-between gap-x-3 gap-y-1">
        <h2 id="foryou-heading" className="text-xl font-semibold tracking-tight text-navy sm:text-2xl">
          For you
        </h2>
        <span className="inline-flex items-center gap-1 text-xs text-ink-muted">
          <Lock className="h-3 w-3" aria-hidden /> Saved on this device only
        </span>
      </div>

      <Panel className="mt-4 divide-y divide-surface-border/70">
        {!mounted ? (
          <SkeletonRows rows={5} />
        ) : (
          <>
            {/* Reminders */}
            <div className="p-4">
              <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-ink-muted">
                <Bell className="h-3.5 w-3.5" aria-hidden /> Deadline reminders
              </h3>
              {alerts.length ? (
                <ul className="mt-2 space-y-1">
                  {alerts.map((a) => (
                    <li key={a.key}>
                      <Link href={`/scholarships/${a.slug}`} className="flex items-center gap-2 rounded-lg px-1.5 py-1.5 transition hover:bg-page">
                        <span className="line-clamp-1 flex-1 text-sm font-medium text-navy">{a.name}</span>
                        <DaysPill days={a.daysLeft} />
                      </Link>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-2 text-sm text-ink-muted">
                  {saved
                    ? "None of your saved scholarships close within your reminder window."
                    : "Save a scholarship to get reminders 30, 15, 7 and 3 days before it closes."}
                </p>
              )}
              <div className="mt-3 flex flex-wrap gap-2 text-xs">
                <Link href="/scholarships" className="inline-flex items-center gap-1 rounded-full border border-surface-border px-2.5 py-1 font-semibold text-navy hover:border-brand-200 hover:text-brand-700">
                  <Bookmark className="h-3 w-3" aria-hidden /> {saved} saved scholarship{saved === 1 ? "" : "s"}
                </Link>
                <Link href="/schemes" className="inline-flex items-center gap-1 rounded-full border border-surface-border px-2.5 py-1 font-semibold text-navy hover:border-brand-200 hover:text-brand-700">
                  <Bookmark className="h-3 w-3" aria-hidden /> {bookmarkIds.length} saved scheme{bookmarkIds.length === 1 ? "" : "s"}
                </Link>
              </div>
            </div>

            {/* Recommendations */}
            <div className="p-4">
              <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-ink-muted">
                <Sparkles className="h-3.5 w-3.5" aria-hidden /> Recommended for you
              </h3>
              {!hasProfile ? (
                <>
                  <p className="mt-2 text-sm text-ink-muted">
                    Add a profile to get matches. It stays in this browser.
                  </p>
                  <div className="mt-3 grid gap-2">
                    <Link href="/scholarships" className="flex items-center gap-2.5 rounded-xl border border-surface-border p-2.5 text-sm font-semibold text-navy transition hover:border-brand-200 hover:bg-brand-50/50">
                      <GraduationCap className="h-4 w-4 text-brand-600" aria-hidden /> Create an academic profile
                    </Link>
                    <Link href="/schemes" className="flex items-center gap-2.5 rounded-xl border border-surface-border p-2.5 text-sm font-semibold text-navy transition hover:border-brand-200 hover:bg-brand-50/50">
                      <Landmark className="h-4 w-4 text-brand-600" aria-hidden /> Check scheme eligibility
                    </Link>
                  </div>
                </>
              ) : recs === null ? (
                <div className="-mx-4 -mb-4 mt-1"><SkeletonRows rows={3} /></div>
              ) : recs.length === 0 ? (
                <p className="mt-2 text-sm text-ink-muted">
                  {recError ? "Recommendations are unavailable right now." : "No strong matches yet. Try adding more details to your profile."}
                </p>
              ) : (
                <ul className="mt-2 space-y-1">
                  {recs.map((r) => (
                    <li key={r.key}>
                      <Link href={r.href} className="block rounded-lg px-1.5 py-1.5 transition hover:bg-page">
                        <span className="line-clamp-1 text-sm font-medium text-navy">{r.title}</span>
                        <span className="text-xs text-ink-muted">
                          {r.kind} · <span className={`font-semibold ${OVERALL_TONE[r.overall] ?? "text-ink-muted"}`}>{r.overall}</span>
                        </span>
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
              {hasProfile ? (
                <p className="mt-2 text-[11px] leading-snug text-ink-subtle">
                  Guidance only. The provider makes the final decision.
                </p>
              ) : null}
            </div>
          </>
        )}
      </Panel>
    </section>
  );
}
