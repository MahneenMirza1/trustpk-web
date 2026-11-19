"use client";

import Link from "next/link";
import { AlertTriangle, Briefcase, GraduationCap, Landmark, RefreshCw, ShieldCheck, University } from "lucide-react";
import { ApiStatusBadge } from "./ApiStatusBadge";
import { GlobalSearch } from "./GlobalSearch";
import { formatCount } from "./parts";
import type { HomeData } from "@/hooks/useHomeData";

type Props = HomeData & { loading: boolean; reload: () => void };

export function HomeHero({ scholarships, jobs, schemes, universities, loading, reload }: Props) {
  const stats = [
    { label: "Open govt. jobs", value: jobs.data?.total, href: "/jobs", Icon: Briefcase, err: jobs.error },
    { label: "Scholarships listed", value: scholarships.data?.total_listed, href: "/scholarships", Icon: GraduationCap, err: scholarships.error },
    { label: "Govt. schemes", value: schemes.data?.total, href: "/schemes", Icon: Landmark, err: schemes.error },
    { label: "Universities checked", value: universities.data?.total, href: "/universities", Icon: University, err: universities.error },
  ];
  const anyError = stats.some((s) => s.err);
  const flagged = universities.data?.hecFlagged ?? 0;

  return (
    <section className="relative overflow-hidden border-b border-surface-border/70 bg-gradient-to-b from-brand-50/80 via-page to-page">
      <div className="pointer-events-none absolute inset-0 grid-bg opacity-50 [mask-image:linear-gradient(to_bottom,black,transparent)]" aria-hidden />
      <div className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-brand-300/20 blur-3xl" aria-hidden />

      <div className="container-page relative grid gap-6 py-8 sm:py-10 lg:grid-cols-[minmax(0,1.45fr)_minmax(0,1fr)] lg:items-start lg:gap-10 lg:py-12">
        <div className="min-w-0">
          <ApiStatusBadge />
          <h1 className="text-[1.85rem] font-semibold leading-[1.15] tracking-tight text-navy sm:text-4xl lg:text-[2.75rem]">
            Verified opportunities and information,{" "}
            <span className="bg-gradient-to-r from-brand-600 to-brand-400 bg-clip-text text-transparent">in one place.</span>
          </h1>
          <p className="mt-3 max-w-2xl text-[15px] leading-relaxed text-ink-muted sm:text-base">
            Find government jobs, scholarships, public schemes and HEC-recognised universities, linked to official
            sources only. Website verification and an AI assistant are coming next.
          </p>
          <div className="mt-5">
            <GlobalSearch />
          </div>
        </div>

        <aside
          aria-label="Live platform summary"
          className="rounded-2xl border border-white/70 bg-white/70 p-4 shadow-card ring-1 ring-brand-100/50 backdrop-blur sm:p-5"
        >
          <div className="flex items-center justify-between">
            <p className="text-xs font-semibold uppercase tracking-wider text-ink-muted">Live on TrustPK</p>
            {anyError && !loading ? (
              <button
                type="button"
                onClick={reload}
                className="inline-flex items-center gap-1 text-xs font-semibold text-brand-700 hover:text-brand-800"
              >
                <RefreshCw className="h-3.5 w-3.5" aria-hidden /> Retry
              </button>
            ) : null}
          </div>
          <ul className="mt-3 grid grid-cols-2 gap-2.5">
            {stats.map(({ label, value, href, Icon, err }) => (
              <li key={label}>
                <Link
                  href={href}
                  className="group flex h-full flex-col rounded-xl border border-surface-border bg-white p-3 transition hover:-translate-y-0.5 hover:border-brand-200 hover:shadow-soft"
                >
                  <Icon className="h-4 w-4 text-brand-600" aria-hidden />
                  <span className="mt-2 text-2xl font-bold tabular-nums text-navy">
                    {loading ? (
                      <span className="inline-block h-7 w-12 animate-pulse rounded bg-page align-middle" aria-label="Loading" />
                    ) : err ? (
                      <span className="text-base font-semibold text-ink-subtle" title="Unavailable right now">—</span>
                    ) : (
                      formatCount(value)
                    )}
                  </span>
                  <span className="text-xs font-medium text-ink-muted group-hover:text-navy">{label}</span>
                </Link>
              </li>
            ))}
          </ul>

          <div className="mt-3 space-y-2 text-xs">
            {flagged > 0 ? (
              <Link
                href="/universities"
                className="flex items-start gap-2 rounded-xl border border-danger/15 bg-danger-soft/60 px-3 py-2 font-medium text-danger transition hover:bg-danger-soft"
              >
                <AlertTriangle className="mt-px h-3.5 w-3.5 shrink-0" aria-hidden />
                {flagged} institution{flagged > 1 ? "s" : ""} flagged by HEC as not recognised. Check before you apply.
              </Link>
            ) : null}
            <p className="flex items-center gap-1.5 text-ink-muted">
              <ShieldCheck className="h-3.5 w-3.5 text-success" aria-hidden />
              Every listing links to its official source.
            </p>
          </div>
        </aside>
      </div>
    </section>
  );
}
