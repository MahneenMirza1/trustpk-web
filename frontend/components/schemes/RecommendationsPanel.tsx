"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, RefreshCw, Sparkles } from "lucide-react";
import { Button } from "@/components/common/Button";
import { getRecommendations } from "@/services/schemesApi";
import type { RecommendationResponse, SchemeProfile } from "@/types/scheme";
import { ApplicationStatusBadge, EligibilityBadge } from "./SchemeStatusBadges";

type Props = {
  profile: SchemeProfile;
  onEditProfile: () => void;
};

export function RecommendationsPanel({ profile, onEditProfile }: Props) {
  const [data, setData] = useState<RecommendationResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const profileKey = JSON.stringify(profile);

  useEffect(() => {
    let mounted = true;
    setLoading(true);
    setError(null);
    getRecommendations(profile, 6)
      .then((res) => mounted && setData(res))
      .catch(() => mounted && setError("Could not calculate recommendations. Please try again."))
      .finally(() => mounted && setLoading(false));
    return () => {
      mounted = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profileKey]);

  return (
    <section className="rounded-3xl border border-brand-200/70 bg-gradient-to-br from-brand-50/70 via-white to-white p-6 shadow-card sm:p-8">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-brand-600">
            <Sparkles className="h-4 w-4" />
            Recommended For You
          </div>
          <h2 className="mt-1 text-xl font-bold text-navy sm:text-2xl">Schemes matching your profile</h2>
          <p className="mt-1 text-xs text-ink-muted">
            Ranked by how many published criteria you meet, whether applications are open, and verification status.
            {data && ` ${data.evaluated} schemes checked.`}
          </p>
        </div>
        <Button type="button" variant="outline" size="sm" onClick={onEditProfile}>
          Edit profile
        </Button>
      </div>

      {loading ? (
        <div className="mt-6 flex items-center gap-2 text-sm text-brand-700">
          <RefreshCw className="h-4 w-4 animate-spin" /> Checking eligibility rules...
        </div>
      ) : error ? (
        <p className="mt-6 rounded-xl border border-danger/20 bg-danger-soft p-3 text-sm text-danger">{error}</p>
      ) : !data?.items.length ? (
        <p className="mt-6 text-sm text-ink-muted">
          No schemes match your profile yet. Adding more details (age, income, education) can surface more results.
        </p>
      ) : (
        <ul className="mt-6 grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
          {data.items.map(({ scheme, eligibility }) => (
            <li key={scheme.id}>
              <Link
                href={`/schemes/${scheme.slug}`}
                className="group flex h-full flex-col justify-between gap-3 rounded-2xl border border-surface-border bg-white p-4 shadow-soft transition hover:-translate-y-0.5 hover:border-brand-300 hover:shadow-card focus:outline-none focus:ring-2 focus:ring-brand-300"
              >
                <div className="space-y-2">
                  <div className="flex flex-wrap gap-1.5">
                    <EligibilityBadge overall={eligibility.overall} />
                    <ApplicationStatusBadge status={scheme.application_status} />
                  </div>
                  <h3 className="font-bold leading-snug text-navy group-hover:text-brand-600">{scheme.name}</h3>
                  <p className="text-xs text-ink-muted">
                    {scheme.region === "Federal" ? "Federal" : scheme.region} · {scheme.category}
                  </p>
                </div>
                <div className="flex items-center justify-between text-xs">
                  <span className="text-ink-muted">
                    <strong className="text-success">{eligibility.matched}</strong> matched
                    {eligibility.unknown + eligibility.manual > 0 && (
                      <>
                        {" "}
                        · <strong className="text-navy">{eligibility.unknown + eligibility.manual}</strong> to confirm
                      </>
                    )}
                  </span>
                  <ArrowRight className="h-4 w-4 text-brand-600 transition group-hover:translate-x-0.5" />
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
