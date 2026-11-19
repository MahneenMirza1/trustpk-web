"use client";

import { use, useEffect, useState } from "react";
import { AlertCircle, ArrowLeft } from "lucide-react";
import { Button } from "@/components/common/Button";
import { ScholarshipDetails } from "@/components/scholarships";
import { getScholarship } from "@/services/scholarshipsApi";
import type { ScholarshipDetail } from "@/types/scholarship";

export default function ScholarshipDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [s, setS] = useState<ScholarshipDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    setLoading(true);
    setError(null);
    getScholarship(id)
      .then((d) => live && setS(d))
      .catch((err: unknown) => {
        if (!live) return;
        const status = typeof err === "object" && err && "status" in err ? (err as { status: number }).status : 500;
        setError(status === 404 ? "This scholarship was not found or has been removed." : "Unable to load this scholarship right now.");
      })
      .finally(() => live && setLoading(false));
    return () => {
      live = false;
    };
  }, [id]);

  return (
    <main className="min-h-screen bg-page pb-20 pt-6 sm:pt-8 lg:pt-10">
      <div className="container-page">
        {loading ? (
          <div className="space-y-6" aria-busy="true">
            <div className="h-48 animate-pulse rounded-3xl border border-surface-border bg-white" />
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
              <div className="h-96 animate-pulse rounded-3xl border border-surface-border bg-white lg:col-span-8" />
              <div className="h-64 animate-pulse rounded-2xl border border-surface-border bg-white lg:col-span-4" />
            </div>
          </div>
        ) : error || !s ? (
          <div className="mx-auto max-w-xl rounded-3xl border border-surface-border bg-white p-8 text-center shadow-card sm:p-12">
            <AlertCircle className="mx-auto h-10 w-10 text-amber-600" />
            <h1 className="mt-4 text-xl font-bold text-navy">Scholarship unavailable</h1>
            <p className="mt-2 text-sm text-ink-muted">{error}</p>
            <Button href="/scholarships" className="mt-6 gap-2"><ArrowLeft className="h-4 w-4" /> Browse scholarships</Button>
          </div>
        ) : (
          <ScholarshipDetails s={s} />
        )}
      </div>
    </main>
  );
}
