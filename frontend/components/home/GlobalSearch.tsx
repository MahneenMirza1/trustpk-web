"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import { ArrowRight, Loader2, Search, X } from "lucide-react";
import { getJobs } from "@/services/jobsApi";
import { getSchemes } from "@/services/schemesApi";
import { getScholarships } from "@/services/scholarshipsApi";
import { getUniversities } from "@/services/universitiesApi";

type Scope = "all" | "scholarships" | "jobs" | "schemes" | "universities";

type Hit = { key: string; title: string; meta: string; href: string };
type Group = { scope: Exclude<Scope, "all">; label: string; total: number; hits: Hit[]; error: boolean };

const SCOPES: { id: Scope; label: string }[] = [
  { id: "all", label: "Everything" },
  { id: "scholarships", label: "Scholarships" },
  { id: "jobs", label: "Jobs" },
  { id: "schemes", label: "Schemes" },
  { id: "universities", label: "Universities" },
];

const SUGGESTIONS = ["PhD", "Computer Science", "Teacher", "Kafaalat", "Lahore"];

const PER_GROUP = 3;

async function searchScope(scope: Exclude<Scope, "all">, q: string): Promise<Omit<Group, "error">> {
  switch (scope) {
    case "scholarships": {
      const r = await getScholarships({ q, page_size: PER_GROUP });
      return {
        scope,
        label: "Scholarships",
        total: r.total,
        hits: r.items.map((s) => ({ key: `s${s.id}`, title: s.name, meta: `${s.provider} · ${s.country}`, href: `/scholarships/${s.slug}` })),
      };
    }
    case "jobs": {
      const r = await getJobs({ keyword: q, page_size: PER_GROUP });
      return {
        scope,
        label: "Government jobs",
        total: r.total,
        hits: r.items.map((j) => ({
          key: `j${j.id}`,
          title: j.title,
          meta: `${j.organization}${j.deadline_str ? ` · closes ${j.deadline_str}` : ""}`,
          href: `/jobs/${j.id}`,
        })),
      };
    }
    case "schemes": {
      const r = await getSchemes({ q, page_size: PER_GROUP });
      return {
        scope,
        label: "Government schemes",
        total: r.total,
        hits: r.items.map((s) => ({ key: `g${s.id}`, title: s.name, meta: `${s.region} · ${s.category}`, href: `/schemes/${s.slug}` })),
      };
    }
    case "universities": {
      const r = await getUniversities({ search: q });
      return {
        scope,
        label: "Universities",
        total: r.length,
        hits: r.slice(0, PER_GROUP).map((u) => ({
          key: `u${u.id}`,
          title: u.name,
          meta: `${u.city} · HEC: ${u.hec_recognition_status}`,
          href: `/universities/${u.id}`,
        })),
      };
    }
  }
}

/** Searches every TrustPK module at once and links into each module with the query pre-filled. */
export function GlobalSearch() {
  const [q, setQ] = useState("");
  const [scope, setScope] = useState<Scope>("all");
  const [groups, setGroups] = useState<Group[] | null>(null);
  const [searched, setSearched] = useState("");
  const [loading, setLoading] = useState(false);
  const seq = useRef(0);

  const run = async (term: string, sc: Scope = scope) => {
    const query = term.trim();
    if (query.length < 2) return;
    const id = ++seq.current;
    setLoading(true);
    setSearched(query);
    const scopes = sc === "all" ? (["scholarships", "jobs", "schemes", "universities"] as const) : [sc];
    const settled = await Promise.allSettled(scopes.map((s) => searchScope(s, query)));
    if (id !== seq.current) return; // a newer search started
    setGroups(
      settled.map((r, i) =>
        r.status === "fulfilled"
          ? { ...r.value, error: false }
          : { scope: scopes[i], label: SCOPES.find((x) => x.id === scopes[i])!.label, total: 0, hits: [], error: true },
      ),
    );
    setLoading(false);
  };

  const clear = () => {
    seq.current++;
    setQ("");
    setGroups(null);
    setLoading(false);
  };

  const anyHits = groups?.some((g) => g.hits.length > 0);

  return (
    <div className="w-full">
      <form
        role="search"
        onSubmit={(e) => {
          e.preventDefault();
          void run(q);
        }}
        className="rounded-2xl border border-white/70 bg-white/85 p-2 shadow-card ring-1 ring-brand-100/60 backdrop-blur"
      >
        <div className="flex items-center gap-2">
          <label htmlFor="home-search" className="sr-only">
            Search scholarships, jobs, schemes and universities
          </label>
          <Search className="ml-2 h-5 w-5 shrink-0 text-brand-600" aria-hidden />
          <input
            id="home-search"
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search scholarships, jobs, schemes, universities…"
            className="h-11 min-w-0 flex-1 bg-transparent text-[15px] text-ink placeholder:text-ink-subtle focus:outline-none [&::-webkit-search-cancel-button]:hidden"
            autoComplete="off"
          />
          {q ? (
            <button
              type="button"
              onClick={clear}
              className="rounded-lg p-1.5 text-ink-subtle hover:bg-page hover:text-navy"
              aria-label="Clear search"
            >
              <X className="h-4 w-4" />
            </button>
          ) : null}
          <button
            type="submit"
            disabled={q.trim().length < 2 || loading}
            className="inline-flex h-11 shrink-0 items-center gap-2 rounded-xl bg-brand-600 px-4 text-sm font-semibold text-white shadow-soft transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-60 sm:px-5"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : <Search className="h-4 w-4 sm:hidden" aria-hidden />}
            <span className="hidden sm:inline">Search</span>
            <span className="sr-only sm:hidden">Search</span>
          </button>
        </div>
        <div className="scrollbar-none mt-2 flex gap-1 overflow-x-auto px-1" role="radiogroup" aria-label="Search in">
          {SCOPES.map((s) => (
            <button
              key={s.id}
              type="button"
              role="radio"
              aria-checked={scope === s.id}
              onClick={() => {
                setScope(s.id);
                if (searched && q.trim() === searched) void run(q, s.id);
              }}
              className={`shrink-0 rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                scope === s.id ? "bg-navy text-white" : "text-ink-muted hover:bg-page hover:text-navy"
              }`}
            >
              {s.label}
            </button>
          ))}
        </div>
      </form>

      {!groups && !loading ? (
        <div className="mt-3 flex flex-wrap items-center gap-1.5 text-xs">
          <span className="text-ink-muted">Try:</span>
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => {
                setQ(s);
                void run(s);
              }}
              className="rounded-full border border-surface-border bg-white/70 px-2.5 py-1 font-medium text-navy transition hover:border-brand-200 hover:bg-white hover:text-brand-700"
            >
              {s}
            </button>
          ))}
        </div>
      ) : null}

      {groups ? (
        <div
          className="mt-3 overflow-hidden rounded-2xl border border-surface-border bg-white shadow-card"
          aria-live="polite"
          aria-busy={loading}
        >
          <div className="flex items-center justify-between border-b border-surface-border px-4 py-2.5 text-xs">
            <span className="font-semibold text-navy">
              Results for &ldquo;{searched}&rdquo;
            </span>
            <button type="button" onClick={clear} className="font-semibold text-ink-muted hover:text-navy">
              Close
            </button>
          </div>
          {!anyHits && groups.every((g) => !g.error) ? (
            <p className="px-4 py-5 text-sm text-ink-muted">
              Nothing found. Try a broader term or a related subject.
            </p>
          ) : (
            <div className="grid max-h-[26rem] gap-px overflow-y-auto bg-surface-border/70 sm:grid-cols-2">
              {groups.map((g) => (
                <section key={g.scope} className="bg-white p-3" aria-label={g.label}>
                  <div className="flex items-center justify-between px-1">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-ink-muted">{g.label}</h3>
                    {g.total > 0 ? (
                      <Link
                        href={`/${g.scope}?q=${encodeURIComponent(searched)}`}
                        className="inline-flex items-center gap-0.5 text-xs font-semibold text-brand-700 hover:text-brand-800"
                      >
                        See all {g.total} <ArrowRight className="h-3 w-3" aria-hidden />
                      </Link>
                    ) : null}
                  </div>
                  {g.error ? (
                    <p className="px-1 py-2 text-xs text-danger">Couldn&apos;t search this module right now.</p>
                  ) : g.hits.length === 0 ? (
                    <p className="px-1 py-2 text-xs text-ink-subtle">No matches.</p>
                  ) : (
                    <ul className="mt-1">
                      {g.hits.map((h) => (
                        <li key={h.key}>
                          <Link href={h.href} className="block rounded-lg px-1.5 py-1.5 transition hover:bg-page">
                            <span className="line-clamp-1 text-sm font-medium text-navy">{h.title}</span>
                            <span className="line-clamp-1 text-xs text-ink-muted">{h.meta}</span>
                          </Link>
                        </li>
                      ))}
                    </ul>
                  )}
                </section>
              ))}
            </div>
          )}
        </div>
      ) : null}
    </div>
  );
}
