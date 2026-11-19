"use client";

import { use, useEffect, useState } from "react";
import { AlertCircle, ArrowLeft } from "lucide-react";
import { Button } from "@/components/common/Button";
import { SchemeDetails } from "@/components/schemes";
import { getSchemeDetail, getSchemeLocations } from "@/services/schemesApi";
import type { LocationsResponse, SchemeDetail } from "@/types/scheme";

type Props = { params: Promise<{ id: string }> };

export default function SchemeDetailPage({ params }: Props) {
  const { id } = use(params);
  const [scheme, setScheme] = useState<SchemeDetail | null>(null);
  const [locations, setLocations] = useState<LocationsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    setLoading(true);
    setError(null);
    getSchemeDetail(id)
      .then((data) => mounted && setScheme(data))
      .catch((err: unknown) => {
        if (!mounted) return;
        const status = typeof err === "object" && err !== null && "status" in err ? (err as { status: number }).status : 500;
        setError(
          status === 404
            ? "This scheme was not found or has been withdrawn."
            : "Unable to load scheme details right now. Please try again."
        );
      })
      .finally(() => mounted && setLoading(false));
    getSchemeLocations()
      .then((l) => mounted && setLocations(l))
      .catch(() => undefined);
    return () => {
      mounted = false;
    };
  }, [id]);

  return (
    <main className="min-h-screen bg-page pb-20 pt-6 sm:pt-8 lg:pt-10">
      <div className="container-page">
        {loading ? (
          <div className="space-y-6" aria-busy="true">
            <div className="h-6 w-36 animate-pulse rounded bg-slate-200" />
            <div className="h-48 w-full animate-pulse rounded-3xl border border-surface-border bg-white p-8 shadow-card">
              <div className="h-6 w-1/3 rounded bg-slate-200" />
              <div className="mt-4 h-10 w-2/3 rounded bg-slate-200" />
              <div className="mt-4 h-4 w-1/2 rounded bg-slate-100" />
            </div>
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
              <div className="h-96 animate-pulse rounded-3xl border border-surface-border bg-white lg:col-span-8" />
              <div className="h-64 animate-pulse rounded-2xl border border-surface-border bg-white lg:col-span-4" />
            </div>
          </div>
        ) : error || !scheme ? (
          <div className="mx-auto max-w-xl rounded-3xl border border-surface-border bg-white p-8 text-center shadow-card sm:p-12">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-amber-50 text-amber-600">
              <AlertCircle className="h-8 w-8" />
            </div>
            <h1 className="mt-4 text-xl font-bold text-navy sm:text-2xl">Scheme unavailable</h1>
            <p className="mt-2 text-sm text-ink-muted">{error}</p>
            <div className="mt-6">
              <Button href="/schemes" className="gap-2 font-semibold">
                <ArrowLeft className="h-4 w-4" />
                Browse Government Schemes
              </Button>
            </div>
          </div>
        ) : (
          <SchemeDetails scheme={scheme} locations={locations} />
        )}
      </div>
    </main>
  );
}
