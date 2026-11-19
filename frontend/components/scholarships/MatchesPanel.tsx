"use client";

import { useEffect, useState } from "react";
import { Info, RefreshCw, Sparkles } from "lucide-react";
import { Button } from "@/components/common/Button";
import { getScholarshipMatches } from "@/services/scholarshipsApi";
import type { MatchResponse, ScholarshipListItem, StudentProfile } from "@/types/scholarship";
import { ScholarshipCard } from "./ScholarshipCard";
import { ScholarshipsEmpty } from "./ScholarshipGrid";

type Props = {
  profile: StudentProfile;
  isSaved: (id: number) => boolean;
  onToggleSaved: (s: ScholarshipListItem) => void;
  onEditProfile: () => void;
  onCount?: (n: number) => void;
};

export function MatchesPanel({ profile, isSaved, onToggleSaved, onEditProfile, onCount }: Props) {
  const [data, setData] = useState<MatchResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const key = JSON.stringify(profile);

  useEffect(() => {
    let live = true;
    setLoading(true);
    setError(null);
    getScholarshipMatches(profile, 24)
      .then((res) => {
        if (!live) return;
        setData(res);
        onCount?.(res.items.length);
      })
      .catch(() => live && setError("Could not compute matches. Please try again."))
      .finally(() => live && setLoading(false));
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  return (
    <section className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3 rounded-2xl border border-brand-200/70 bg-gradient-to-br from-brand-50/70 via-white to-white p-5 shadow-card">
        <div>
          <p className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-brand-600">
            <Sparkles className="h-4 w-4" /> Recommended for you
          </p>
          <h2 className="mt-1 text-xl font-bold text-navy">
            {profile.field_of_study ? `Scholarships for ${profile.field_of_study}` : "Scholarships matching your profile"}
          </h2>
          <p className="mt-1 flex items-start gap-1.5 text-xs text-ink-muted">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            Ranked by semantic relevance to your field, interests and goals plus published criteria — related fields like
            Zoology, Genetics and Biotechnology are recognised. Guidance only, not an admission decision.
          </p>
        </div>
        <Button type="button" variant="outline" size="sm" onClick={onEditProfile}>Edit profile</Button>
      </div>

      {loading ? (
        <div className="flex items-center gap-2 text-sm text-brand-700"><RefreshCw className="h-4 w-4 animate-spin" /> Matching your profile…</div>
      ) : error ? (
        <p className="rounded-xl border border-danger/20 bg-danger-soft p-3 text-sm text-danger">{error}</p>
      ) : !data?.items.length ? (
        <ScholarshipsEmpty title="No matches yet" text="Try adding your desired degree, field of study and CGPA, or widen your preferred countries." />
      ) : (
        <>
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {data.items.map((m) => (
              <ScholarshipCard key={m.scholarship.id} scholarship={m.scholarship} saved={isSaved(m.scholarship.id)}
                onToggleSaved={onToggleSaved} eligibility={m.eligibility.overall} reasons={m.reasons} />
            ))}
          </div>
          <p className="text-center text-xs text-ink-subtle">
            {data.evaluated} scholarships evaluated · {data.matching_method}
          </p>
        </>
      )}
    </section>
  );
}
