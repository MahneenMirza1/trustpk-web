"use client";

import { ExternalLink, ShieldAlert, ShieldCheck } from "lucide-react";
import type { SchemeDetail } from "@/types/scheme";

/** Only government/statutory HTTPS links (validated by the backend) get a live Apply button. */
export function OfficialApplyButton({ scheme }: { scheme: SchemeDetail }) {
  const target = scheme.apply_url || scheme.official_url;
  const applyLabel =
    scheme.application_status === "Open" || scheme.application_status === "Rolling"
      ? "Apply on Official Portal"
      : "Visit Official Portal";

  if (!scheme.official_link_valid) {
    return (
      <div className="rounded-xl border border-warning/30 bg-warning-soft p-3 text-xs text-amber-800">
        <div className="flex items-center gap-1.5 font-semibold">
          <ShieldAlert className="h-4 w-4" /> Official link under review
        </div>
        <p className="mt-1">{scheme.official_link_reason} Please search for the scheme on the department&apos;s own website.</p>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <a
        href={target}
        target="_blank"
        rel="noopener noreferrer"
        className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-[12px] bg-brand-600 px-5 text-sm font-semibold text-white shadow-soft transition hover:bg-brand-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2"
      >
        {applyLabel}
        <ExternalLink className="h-4 w-4" />
      </a>
      {scheme.apply_url && scheme.apply_url !== scheme.official_url && (
        <a
          href={scheme.official_url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex h-10 w-full items-center justify-center gap-2 rounded-[12px] border border-brand-200 bg-white px-5 text-sm font-medium text-brand-700 transition hover:bg-brand-50"
        >
          Official scheme page
          <ExternalLink className="h-3.5 w-3.5" />
        </a>
      )}
      <p className="flex items-center gap-1.5 text-xs text-ink-muted">
        <ShieldCheck className="h-3.5 w-3.5 text-success" />
        {new URL(target).hostname} · {scheme.official_link_reason}
      </p>
    </div>
  );
}
