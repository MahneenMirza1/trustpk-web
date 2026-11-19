"use client";

import { useEffect, useState } from "react";
import { Bookmark, CalendarDays, Compass, Sparkles } from "lucide-react";
import Link from "next/link";
import {
  DeadlineAlerts,
  DeadlineCalendar,
  MatchesPanel,
  ScholarshipFilters,
  ScholarshipGrid,
  ScholarshipsEmpty,
  ScholarshipsHeader,
  ScholarshipsLoading,
  StudentProfileModal,
  TrackerBoard,
} from "@/components/scholarships";
import { Button } from "@/components/common/Button";
import { useScholarships } from "@/hooks/useScholarships";
import { useScholarshipTracker } from "@/hooks/useScholarshipTracker";
import { getScholarships } from "@/services/scholarshipsApi";
import type { ScholarshipListItem } from "@/types/scholarship";

type Tab = "discover" | "matches" | "saved" | "calendar";

export default function ScholarshipsPage() {
  const list = useScholarships();
  const tracker = useScholarshipTracker();
  const [tab, setTab] = useState<Tab>("discover");
  const [profileOpen, setProfileOpen] = useState(false);
  const [matchCount, setMatchCount] = useState<number | null>(null);

  // Keep saved snapshots (deadline/status) fresh so reminders use current verified dates.
  const savedKey = tracker.savedIds.join(",");
  useEffect(() => {
    if (!tracker.savedIds.length) return;
    getScholarships({ ids: tracker.savedIds, page_size: 100, show_expired: true })
      .then((res) => res.items.forEach((s) => tracker.track(s, tracker.tracked[s.id]?.status)))
      .catch(() => undefined);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [savedKey]);

  const tabs: { id: Tab; label: string; Icon: typeof Compass; badge?: number }[] = [
    { id: "discover", label: "Discover", Icon: Compass },
    { id: "matches", label: "For You", Icon: Sparkles, badge: matchCount ?? undefined },
    { id: "saved", label: "Saved & Tracking", Icon: Bookmark, badge: tracker.alerts.length || undefined },
    { id: "calendar", label: "Deadline Calendar", Icon: CalendarDays },
  ];

  const toggle = (s: ScholarshipListItem) => tracker.toggleSaved(s);

  return (
    <main className="min-h-screen bg-page pb-20 pt-6 sm:pt-8 lg:pt-10">
      <div className="container-page space-y-8">
        <ScholarshipsHeader stats={list.stats} savedCount={tracker.savedIds.length} matchCount={matchCount}
          hasProfile={Boolean(tracker.profile)} onOpenProfile={() => setProfileOpen(true)} />

        {tracker.alerts.length > 0 && tab !== "saved" && (
          <button type="button" onClick={() => setTab("saved")}
            className="w-full rounded-2xl border border-amber-200 bg-amber-50 p-3 text-left text-sm font-semibold text-amber-800 hover:bg-amber-100">
            🔔 {tracker.alerts.length} saved scholarship deadline{tracker.alerts.length > 1 ? "s" : ""} coming up — view alerts
          </button>
        )}

        <div role="tablist" className="flex flex-wrap gap-1 rounded-2xl border border-surface-border bg-white p-1.5 shadow-soft">
          {tabs.map(({ id, label, Icon, badge }) => (
            <button key={id} role="tab" type="button" aria-selected={tab === id} onClick={() => setTab(id)}
              className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-semibold transition ${tab === id ? "bg-navy text-white shadow-soft" : "text-ink-muted hover:bg-page hover:text-navy"}`}>
              <Icon className="h-4 w-4" /> {label}
              {badge ? <span className={`rounded-full px-1.5 text-xs ${tab === id ? "bg-white/20" : "bg-brand-100 text-brand-700"}`}>{badge}</span> : null}
            </button>
          ))}
        </div>

        {tab === "discover" && (
          <>
            <ScholarshipFilters filters={list.filters} options={list.options} total={list.total} searchMethod={list.searchMethod}
              onChange={list.updateFilters} onReset={list.resetFilters} />
            {list.error && (
              <div className="flex items-center justify-between rounded-2xl border border-danger/30 bg-danger-soft p-4 text-sm text-danger">
                {list.error}
                <button type="button" onClick={list.refetch} className="font-semibold underline">Retry</button>
              </div>
            )}
            {list.loading ? <ScholarshipsLoading /> : list.items.length === 0 && !list.error ? (
              <ScholarshipsEmpty title="No scholarships match these filters"
                text="Try a broader field, another degree level, or clear filters. Semantic search also finds related subjects."
                onReset={list.resetFilters} />
            ) : (
              <ScholarshipGrid items={list.items} total={list.total} page={list.page} totalPages={list.totalPages}
                onPageChange={(p) => { list.setPage(p); window.scrollTo({ top: 0, behavior: "smooth" }); }}
                isSaved={tracker.isSaved} onToggleSaved={toggle} />
            )}
            {list.stats && list.stats.recently_added.length > 0 && (
              <section className="rounded-2xl border border-surface-border bg-white p-5 shadow-soft">
                <h2 className="font-bold text-navy">Recently added</h2>
                <ul className="mt-2 grid grid-cols-1 gap-1 text-sm sm:grid-cols-2 lg:grid-cols-3">
                  {list.stats.recently_added.map((s) => (
                    <li key={s.id}><Link href={`/scholarships/${s.slug}`} className="text-brand-700 hover:underline">{s.name}</Link></li>
                  ))}
                </ul>
              </section>
            )}
          </>
        )}

        {tab === "matches" && (tracker.profile ? (
          <MatchesPanel profile={tracker.profile} isSaved={tracker.isSaved} onToggleSaved={toggle}
            onEditProfile={() => setProfileOpen(true)} onCount={setMatchCount} />
        ) : (
          <div className="mx-auto max-w-xl rounded-3xl border border-surface-border bg-white p-8 text-center shadow-card">
            <Sparkles className="mx-auto h-8 w-8 text-brand-600" />
            <h2 className="mt-3 text-xl font-bold text-navy">Get personalised matches</h2>
            <p className="mt-2 text-sm text-ink-muted">Tell us your field, degree goal and grades. Your profile stays on this device.</p>
            <Button type="button" className="mt-5" onClick={() => setProfileOpen(true)}>Create my academic profile</Button>
          </div>
        ))}

        {tab === "saved" && (
          <div className="space-y-6">
            <DeadlineAlerts alerts={tracker.alerts} reminders={tracker.reminders} onDismiss={tracker.dismissAlert}
              onRemindersChange={tracker.setReminders} />
            <TrackerBoard tracked={tracker.tracked} onMove={tracker.setStatus} onRemove={tracker.untrack} />
          </div>
        )}

        {tab === "calendar" && (
          <div className="space-y-6">
            <DeadlineCalendar savedIds={tracker.savedIds} />
            {list.stats && list.stats.upcoming_deadlines.length > 0 && (
              <section className="rounded-2xl border border-surface-border bg-white p-5 shadow-soft">
                <h2 className="font-bold text-navy">Upcoming verified deadlines</h2>
                <ul className="mt-2 divide-y divide-surface-border/70 text-sm">
                  {list.stats.upcoming_deadlines.map((s) => (
                    <li key={s.id} className="flex justify-between gap-3 py-2">
                      <Link href={`/scholarships/${s.slug}`} className="font-medium text-navy hover:text-brand-600">{s.name}</Link>
                      <span className="shrink-0 text-ink-muted">{s.deadline} · {s.days_remaining} days</span>
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </div>
        )}
      </div>

      <StudentProfileModal isOpen={profileOpen} onClose={() => setProfileOpen(false)} profile={tracker.profile}
        onSave={(p) => { tracker.saveProfile(p); setTab("matches"); }} onClear={() => { tracker.clearProfile(); setMatchCount(null); }} />
    </main>
  );
}
