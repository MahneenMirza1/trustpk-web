"use client";

import { useState } from "react";
import {
  ArrowLeft,
  Bookmark,
  Building2,
  CheckCircle2,
  FileText,
  Gift,
  Info,
  ListChecks,
  MapPin,
  Phone,
  ShieldCheck,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { Button } from "@/components/common/Button";
import { useBookmarks, useSchemeProfile } from "@/hooks/useSchemeStorage";
import { checkSchemeEligibility } from "@/services/schemesApi";
import type { EligibilityResult, LocationsResponse, SchemeDetail } from "@/types/scheme";
import { EligibilityChecklist } from "./EligibilityChecklist";
import { EligibilityProfileModal } from "./EligibilityProfileModal";
import { OfficialApplyButton } from "./OfficialApplyButton";
import {
  ApplicationStatusBadge,
  DeadlineCountdown,
  ProgramStatusBadge,
  formatVerifiedDate,
} from "./SchemeStatusBadges";

function Section({
  icon: Icon,
  title,
  children,
}: {
  icon: typeof Info;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <section className="rounded-3xl border border-surface-border bg-white p-6 shadow-card sm:p-8">
      <h2 className="flex items-center gap-2 text-lg font-bold text-navy">
        <Icon className="h-5 w-5 text-brand-600" />
        {title}
      </h2>
      <div className="mt-4">{children}</div>
    </section>
  );
}

function BulletList({ items, numbered = false }: { items: string[]; numbered?: boolean }) {
  const Tag = numbered ? "ol" : "ul";
  return (
    <Tag className={`space-y-2 text-sm leading-relaxed text-ink ${numbered ? "list-decimal pl-5" : ""}`}>
      {items.map((item, i) => (
        <li key={i} className={numbered ? "pl-1" : "flex gap-2"}>
          {!numbered && <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-success" />}
          <span>{item}</span>
        </li>
      ))}
    </Tag>
  );
}

const NotPublished = ({ what }: { what: string }) => (
  <p className="rounded-xl border border-dashed border-surface-border bg-page p-4 text-sm text-ink-muted">
    {what} not yet verified by TrustPK. Please check the official portal.
  </p>
);

export function SchemeDetails({ scheme, locations }: { scheme: SchemeDetail; locations: LocationsResponse | null }) {
  const { isBookmarked, toggleBookmark } = useBookmarks();
  const { profile, saveProfile, clearProfile } = useSchemeProfile();
  const [profileOpen, setProfileOpen] = useState(false);
  const [result, setResult] = useState<EligibilityResult | null>(null);
  const [checking, setChecking] = useState(false);
  const [checkError, setCheckError] = useState<string | null>(null);

  const bookmarked = isBookmarked(scheme.id);
  const verified = formatVerifiedDate(scheme.last_verified_at);

  const runCheck = async (p = profile) => {
    if (!p) {
      setProfileOpen(true);
      return;
    }
    setChecking(true);
    setCheckError(null);
    try {
      setResult(await checkSchemeEligibility(scheme.slug, p));
    } catch {
      setCheckError("Eligibility check failed. Please try again.");
    } finally {
      setChecking(false);
    }
  };

  return (
    <div className="space-y-6">
      <Button href="/schemes" variant="ghost" size="sm" className="gap-1.5 text-ink-muted">
        <ArrowLeft className="h-4 w-4" /> All schemes
      </Button>

      {/* Header */}
      <div className="relative overflow-hidden rounded-3xl border border-surface-border bg-gradient-to-br from-brand-50/80 via-white to-white p-6 shadow-soft sm:p-8">
        <div className="pointer-events-none absolute -right-20 -top-20 h-64 w-64 rounded-full bg-brand-200/40 blur-3xl" />
        <div className="relative flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl space-y-3">
            <div className="flex flex-wrap gap-1.5">
              <span className="inline-flex items-center rounded-md bg-brand-50 px-2.5 py-1 text-xs font-semibold text-brand-700">
                {scheme.category}
              </span>
              <ProgramStatusBadge status={scheme.program_status} />
              <ApplicationStatusBadge status={scheme.application_status} />
              {scheme.is_demo && (
                <span className="inline-flex items-center rounded-full border border-warning/30 bg-warning-soft px-2.5 py-0.5 text-xs font-semibold text-amber-700">
                  Demo data — not a real scheme record
                </span>
              )}
            </div>
            <h1 className="text-2xl font-black tracking-tight text-navy sm:text-3xl lg:text-4xl">{scheme.name}</h1>
            <div className="flex flex-wrap gap-x-5 gap-y-1 text-sm text-ink-muted">
              <span className="inline-flex items-center gap-1.5">
                <Building2 className="h-4 w-4 text-ink-subtle" />
                {scheme.department}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <MapPin className="h-4 w-4 text-ink-subtle" />
                {scheme.region === "Federal" ? "Federal — all of Pakistan" : scheme.region}
              </span>
            </div>
            <p className="text-base leading-relaxed text-ink-muted">{scheme.short_description}</p>
          </div>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => toggleBookmark(scheme.id)}
            aria-pressed={bookmarked}
            className="gap-1.5"
          >
            <Bookmark className={`h-4 w-4 ${bookmarked ? "fill-brand-600 text-brand-600" : ""}`} />
            {bookmarked ? "Saved" : "Save"}
          </Button>
        </div>
      </div>

      {scheme.program_status === "Verification Pending" && (
        <div className="flex items-start gap-3 rounded-2xl border border-brand-200 bg-brand-50/70 p-4 text-sm text-brand-900">
          <Info className="mt-0.5 h-5 w-5 shrink-0 text-brand-600" />
          <p>
            TrustPK has confirmed this scheme&apos;s official portal, but could not yet verify its benefits, eligibility or
            dates. Only rely on information shown on the official portal.
          </p>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Main column */}
        <div className="space-y-6 lg:col-span-8">
          {scheme.description && (
            <Section icon={Info} title="About this scheme">
              <p className="text-sm leading-relaxed text-ink">{scheme.description}</p>
            </Section>
          )}

          <Section icon={Gift} title="Benefits">
            {scheme.benefits?.length ? <BulletList items={scheme.benefits} /> : <NotPublished what="Benefits" />}
          </Section>

          <Section icon={UserCheck} title="Eligibility criteria">
            {scheme.eligibility_criteria?.length ? (
              <BulletList items={scheme.eligibility_criteria} />
            ) : (
              <NotPublished what="Eligibility criteria" />
            )}
            {scheme.districts?.length ? (
              <div className="mt-4 rounded-xl bg-page p-3 text-xs text-ink-muted">
                <strong className="text-navy">Only in these districts:</strong> {scheme.districts.join(", ")}
              </div>
            ) : null}
          </Section>

          <Section icon={Sparkles} title="Check my eligibility">
            {result ? (
              <div className="space-y-4">
                <EligibilityChecklist result={result} />
                <div className="flex flex-wrap gap-2">
                  <Button type="button" variant="outline" size="sm" onClick={() => setProfileOpen(true)}>
                    Update my answers
                  </Button>
                </div>
              </div>
            ) : (
              <div className="space-y-3">
                <p className="text-sm text-ink-muted">
                  Compare your profile against every published criterion. You&apos;ll see exactly which criteria you meet,
                  which you don&apos;t, and what the department will confirm.
                </p>
                {checkError && <p className="text-sm text-danger">{checkError}</p>}
                <Button type="button" onClick={() => runCheck()} loading={checking} className="gap-2">
                  <ListChecks className="h-4 w-4" />
                  {profile ? "Check with my saved profile" : "Enter my details"}
                </Button>
              </div>
            )}
          </Section>

          <Section icon={FileText} title="Required documents">
            {scheme.required_documents?.length ? (
              <BulletList items={scheme.required_documents} />
            ) : (
              <NotPublished what="Required documents" />
            )}
          </Section>

          <Section icon={ListChecks} title="How to apply">
            {scheme.application_process?.length ? (
              <BulletList items={scheme.application_process} numbered />
            ) : (
              <NotPublished what="The application process" />
            )}
          </Section>
        </div>

        {/* Sidebar */}
        <aside className="space-y-6 lg:col-span-4">
          <div className="space-y-4 rounded-2xl border border-surface-border bg-white p-6 shadow-card lg:sticky lg:top-24">
            <div>
              <h2 className="text-sm font-bold uppercase tracking-wider text-ink-muted">Status</h2>
              <dl className="mt-3 space-y-2 text-sm">
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-ink-muted">Programme</dt>
                  <dd>
                    <ProgramStatusBadge status={scheme.program_status} />
                  </dd>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-ink-muted">Applications</dt>
                  <dd>
                    <ApplicationStatusBadge status={scheme.application_status} />
                  </dd>
                </div>
              </dl>
              <div className="mt-3">
                <DeadlineCountdown
                  closingDate={scheme.closing_date}
                  daysRemaining={scheme.days_remaining}
                  state={scheme.deadline_state}
                  size="md"
                />
              </div>
              {scheme.program_status === "Active" && scheme.application_status === "Closed" && (
                <p className="mt-2 text-xs text-ink-muted">
                  The application window is closed, but the programme itself is still running.
                </p>
              )}
            </div>

            <OfficialApplyButton scheme={scheme} />

            {scheme.helpline && (
              <p className="flex items-center gap-2 border-t border-surface-border pt-4 text-sm text-ink">
                <Phone className="h-4 w-4 text-brand-600" />
                Helpline: <strong className="text-navy">{scheme.helpline}</strong>
              </p>
            )}
          </div>

          <div className="rounded-2xl border border-surface-border bg-white p-6 text-xs leading-relaxed text-ink-muted shadow-soft">
            <h2 className="flex items-center gap-1.5 text-sm font-bold text-navy">
              <ShieldCheck className="h-4 w-4 text-success" />
              Verification
            </h2>
            <p className="mt-2">
              {verified ? (
                <>
                  Last verified on <strong className="text-navy">{verified}</strong>.
                </>
              ) : (
                "Not yet verified by TrustPK."
              )}
            </p>
            {scheme.verification_notes && <p className="mt-2">{scheme.verification_notes}</p>}
          </div>
        </aside>
      </div>

      <EligibilityProfileModal
        isOpen={profileOpen}
        onClose={() => setProfileOpen(false)}
        profile={profile}
        locations={locations}
        onSave={(p) => {
          saveProfile(p);
          runCheck(p);
        }}
        onClear={() => {
          clearProfile();
          setResult(null);
        }}
      />
    </div>
  );
}
