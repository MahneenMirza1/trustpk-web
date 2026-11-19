"use client";

import { useState } from "react";
import {
  ArrowLeft,
  Bookmark,
  Building2,
  CheckCircle2,
  ExternalLink,
  FileText,
  Gift,
  Globe2,
  Info,
  ListChecks,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  UserCheck,
  XCircle,
} from "lucide-react";
import { Button } from "@/components/common/Button";
import { EligibilityChecklist } from "@/components/schemes/EligibilityChecklist";
import { DeadlineCountdown, formatVerifiedDate } from "@/components/schemes/SchemeStatusBadges";
import { useScholarshipTracker } from "@/hooks/useScholarshipTracker";
import { checkScholarshipEligibility } from "@/services/scholarshipsApi";
import type { EligibilityResult } from "@/types/scheme";
import type { ScholarshipDetail, ScholarshipEligibility } from "@/types/scholarship";
import { LEVEL_LABELS, TRACKING_STATUSES } from "@/types/scholarship";
import { FundingBadge, LevelChips, ScholarshipApplicationBadge, ScholarshipProgramBadge } from "./ScholarshipBadges";
import { StudentProfileModal } from "./StudentProfileModal";

function Section({ icon: Icon, title, children }: { icon: typeof Info; title: string; children: React.ReactNode }) {
  return (
    <section className="rounded-3xl border border-surface-border bg-white p-6 shadow-card sm:p-8">
      <h2 className="flex items-center gap-2 text-lg font-bold text-navy"><Icon className="h-5 w-5 text-brand-600" /> {title}</h2>
      <div className="mt-4">{children}</div>
    </section>
  );
}

const Bullets = ({ items, numbered }: { items: string[]; numbered?: boolean }) =>
  numbered ? (
    <ol className="list-decimal space-y-2 pl-5 text-sm leading-relaxed text-ink">{items.map((t, i) => <li key={i}>{t}</li>)}</ol>
  ) : (
    <ul className="space-y-2 text-sm leading-relaxed text-ink">
      {items.map((t, i) => (
        <li key={i} className="flex gap-2"><CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-success" /><span>{t}</span></li>
      ))}
    </ul>
  );

const NotVerified = ({ what }: { what: string }) => (
  <p className="rounded-xl border border-dashed border-surface-border bg-page p-4 text-sm text-ink-muted">
    {what} not verified by TrustPK yet — please check the official page.
  </p>
);

function Cover({ label, value }: { label: string; value: boolean | null }) {
  return (
    <div className="flex items-center gap-2 rounded-xl border border-surface-border p-3 text-sm">
      {value === true ? <CheckCircle2 className="h-4 w-4 text-success" /> : value === false ? <XCircle className="h-4 w-4 text-danger" /> : <Info className="h-4 w-4 text-ink-subtle" />}
      <span className="font-medium text-navy">{label}</span>
      <span className="ml-auto text-xs text-ink-muted">{value === true ? "Covered" : value === false ? "Not covered" : "Not verified"}</span>
    </div>
  );
}

export function ScholarshipDetails({ s }: { s: ScholarshipDetail }) {
  const tracker = useScholarshipTracker();
  const [profileOpen, setProfileOpen] = useState(false);
  const [result, setResult] = useState<ScholarshipEligibility | null>(null);
  const [checking, setChecking] = useState(false);
  const [checkError, setCheckError] = useState<string | null>(null);
  const tracked = tracker.tracked[s.id];
  const verified = formatVerifiedDate(s.last_verified_at);
  const target = s.apply_url || s.official_url;

  const run = async (p = tracker.profile) => {
    if (!p) return setProfileOpen(true);
    setChecking(true);
    setCheckError(null);
    try {
      setResult(await checkScholarshipEligibility(s.slug, p));
    } catch {
      setCheckError("Eligibility check failed. Please try again.");
    } finally {
      setChecking(false);
    }
  };

  const facts: [string, string | null][] = [
    ["Degree levels", s.degree_levels.map((l) => LEVEL_LABELS[l]).join(", ")],
    ["Fields", (s.fields ?? ["All fields"]).join(", ")],
    ["Minimum CGPA", s.min_cgpa ? `${s.min_cgpa} / 4.0` : null],
    ["Minimum percentage", s.min_percentage ? `${s.min_percentage}%` : null],
    ["Language", s.language_requirements],
    ["Required education", s.required_education],
    ["Age limit", s.max_age ? `Up to ${s.max_age}` : null],
    ["Nationality", s.nationality_restriction],
    ["Province / domicile", s.province_restriction?.join(", ") ?? null],
    ["Programme type", s.program_type === "both" ? "Coursework or research" : s.program_type],
  ];

  return (
    <div className="space-y-6">
      <Button href="/scholarships" variant="ghost" size="sm" className="gap-1.5 text-ink-muted"><ArrowLeft className="h-4 w-4" /> All scholarships</Button>

      <div className="relative overflow-hidden rounded-3xl border border-surface-border bg-gradient-to-br from-brand-50/80 via-white to-white p-6 shadow-soft sm:p-8">
        <div className="pointer-events-none absolute -right-20 -top-20 h-64 w-64 rounded-full bg-brand-200/40 blur-3xl" />
        <div className="relative flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl space-y-3">
            <div className="flex flex-wrap gap-1.5">
              <FundingBadge funding={s.funding_type} />
              <ScholarshipProgramBadge status={s.program_status} />
              <ScholarshipApplicationBadge status={s.application_status} />
            </div>
            <h1 className="text-2xl font-black tracking-tight text-navy sm:text-3xl lg:text-4xl">{s.name}</h1>
            <div className="flex flex-wrap gap-x-5 gap-y-1 text-sm text-ink-muted">
              <span className="inline-flex items-center gap-1.5"><Building2 className="h-4 w-4" /> {s.provider}</span>
              <span className="inline-flex items-center gap-1.5"><Globe2 className="h-4 w-4" /> {s.country}{s.university ? ` · ${s.university}` : ""}</span>
            </div>
            <LevelChips levels={s.degree_levels} />
            <p className="text-base leading-relaxed text-ink-muted">{s.description}</p>
          </div>
          <Button type="button" variant="outline" size="sm" aria-pressed={Boolean(tracked)} onClick={() => tracker.toggleSaved(s)} className="gap-1.5">
            <Bookmark className={`h-4 w-4 ${tracked ? "fill-brand-600 text-brand-600" : ""}`} /> {tracked ? "Saved" : "Save"}
          </Button>
        </div>
      </div>

      {s.program_status === "Verification Pending" && (
        <div className="flex items-start gap-3 rounded-2xl border border-brand-200 bg-brand-50/70 p-4 text-sm text-brand-900">
          <Info className="mt-0.5 h-5 w-5 shrink-0 text-brand-600" />
          TrustPK confirmed this scholarship on an official source but has not yet verified its eligibility, funding or dates.
          Rely only on the official page.
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-8">
          <Section icon={Gift} title="Funding & benefits">
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              <Cover label="Tuition" value={s.covers_tuition} />
              <Cover label="Stipend / living allowance" value={s.covers_stipend} />
              <Cover label="Accommodation" value={s.covers_accommodation} />
              <Cover label="Travel" value={s.covers_travel} />
            </div>
            <div className="mt-4">{s.benefits?.length ? <Bullets items={s.benefits} /> : <NotVerified what="Benefit details" />}</div>
          </Section>

          <Section icon={UserCheck} title="Eligibility">
            <dl className="mb-4 grid grid-cols-1 gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
              {facts.filter(([, v]) => v).map(([k, v]) => (
                <div key={k} className="flex justify-between gap-3 border-b border-surface-border/60 py-1.5">
                  <dt className="text-ink-muted">{k}</dt><dd className="text-right font-medium text-navy">{v}</dd>
                </div>
              ))}
            </dl>
            {s.eligibility_criteria?.length ? <Bullets items={s.eligibility_criteria} /> : <NotVerified what="Eligibility criteria" />}
          </Section>

          <Section icon={Sparkles} title="Check my eligibility">
            {result ? (
              <div className="space-y-4">
                <EligibilityChecklist result={{ ...result, scheme_id: result.scholarship_id, score: 0 } as EligibilityResult} />
                <p className="rounded-xl bg-page p-3 text-xs text-ink-muted">{result.disclaimer}</p>
                <Button type="button" variant="outline" size="sm" onClick={() => setProfileOpen(true)}>Update my answers</Button>
              </div>
            ) : (
              <div className="space-y-3">
                <p className="text-sm text-ink-muted">
                  See which published requirements you meet (✓), don&apos;t meet (✗), or haven&apos;t told us about yet (?).
                </p>
                {checkError && <p className="text-sm text-danger">{checkError}</p>}
                <Button type="button" onClick={() => run()} loading={checking} className="gap-2">
                  <ListChecks className="h-4 w-4" /> {tracker.profile ? "Check with my saved profile" : "Enter my details"}
                </Button>
              </div>
            )}
          </Section>

          <Section icon={FileText} title="Required documents">
            {s.required_documents?.length ? <Bullets items={s.required_documents} /> : <NotVerified what="Required documents" />}
          </Section>
          <Section icon={ListChecks} title="How to apply">
            {s.application_process?.length ? <Bullets items={s.application_process} numbered /> : <NotVerified what="The application procedure" />}
          </Section>
        </div>

        <aside className="space-y-6 lg:col-span-4">
          <div className="space-y-4 rounded-2xl border border-surface-border bg-white p-6 shadow-card lg:sticky lg:top-24">
            <div className="space-y-2 text-sm">
              <h2 className="text-sm font-bold uppercase tracking-wider text-ink-muted">Status</h2>
              <div className="flex justify-between"><span className="text-ink-muted">Programme</span><ScholarshipProgramBadge status={s.program_status} /></div>
              <div className="flex justify-between"><span className="text-ink-muted">Applications</span><ScholarshipApplicationBadge status={s.application_status} /></div>
              {s.opening_date && <p className="text-xs text-ink-muted">Opens: <strong className="text-navy">{s.opening_date}</strong></p>}
              {s.deadline && <DeadlineCountdown closingDate={s.deadline} daysRemaining={s.days_remaining} state={s.deadline_state} size="md" />}
              {s.window_note && <p className="text-xs text-ink-muted">{s.window_note}</p>}
              {s.program_status === "Active" && s.application_status === "Closed" && (
                <p className="text-xs text-ink-muted">This round is closed, but the scholarship programme continues — watch for the next round.</p>
              )}
            </div>

            {s.official_link_valid ? (
              <div className="space-y-2">
                <a href={target} target="_blank" rel="noopener noreferrer"
                  className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-[12px] bg-brand-600 px-5 text-sm font-semibold text-white shadow-soft transition hover:bg-brand-700">
                  {s.application_status === "Open" ? "Apply Now on Official Site" : "Visit Official Site"} <ExternalLink className="h-4 w-4" />
                </a>
                <p className="flex items-center gap-1.5 text-xs text-ink-muted"><ShieldCheck className="h-3.5 w-3.5 text-success" /> {new URL(target).hostname} · {s.official_link_reason}</p>
              </div>
            ) : (
              <div className="rounded-xl border border-warning/30 bg-warning-soft p-3 text-xs text-amber-800">
                <p className="flex items-center gap-1.5 font-semibold"><ShieldAlert className="h-4 w-4" /> Official link under review</p>
                <p className="mt-1">{s.official_link_reason}</p>
              </div>
            )}

            <div className="border-t border-surface-border pt-4">
              <label htmlFor="track-status" className="text-xs font-semibold uppercase tracking-wider text-ink-muted">My application</label>
              <select id="track-status" value={tracked?.status ?? ""}
                onChange={(e) => (e.target.value ? tracker.track(s, e.target.value as (typeof TRACKING_STATUSES)[number]) : tracker.untrack(s.id))}
                className="mt-1 w-full rounded-xl border border-surface-border px-3 py-2 text-sm">
                <option value="">Not tracking</option>
                {TRACKING_STATUSES.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
              {tracked && s.deadline && <p className="mt-1 text-xs text-ink-muted">You&apos;ll get in-app reminders before the deadline.</p>}
            </div>
          </div>

          <div className="rounded-2xl border border-surface-border bg-white p-6 text-xs leading-relaxed text-ink-muted shadow-soft">
            <h2 className="flex items-center gap-1.5 text-sm font-bold text-navy"><ShieldCheck className="h-4 w-4 text-success" /> Source & verification</h2>
            <p className="mt-2">{verified ? <>Last verified <strong className="text-navy">{verified}</strong>.</> : "Not yet verified by TrustPK."}</p>
            {s.verification_notes && <p className="mt-2">{s.verification_notes}</p>}
            <a href={s.source_url} target="_blank" rel="noopener noreferrer" className="mt-2 inline-flex items-center gap-1 break-all text-brand-700 hover:underline">
              Source page <ExternalLink className="h-3 w-3 shrink-0" />
            </a>
          </div>
        </aside>
      </div>

      <StudentProfileModal isOpen={profileOpen} onClose={() => setProfileOpen(false)} profile={tracker.profile}
        onSave={(p) => { tracker.saveProfile(p); run(p); }} onClear={() => { tracker.clearProfile(); setResult(null); }} />
    </div>
  );
}
