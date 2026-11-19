"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { AlertTriangle, CalendarClock, CheckCircle2, Copy, ExternalLink, History, Inbox, ListChecks, Pencil, Plus, Power, RefreshCw, Trash2 } from "lucide-react";
import { Button } from "@/components/common/Button";
import { formatVerifiedDate } from "@/components/schemes/SchemeStatusBadges";
import { scholarshipAdminApi as api } from "@/services/scholarshipsApi";
import type {
  AdminScholarshipDetail,
  AdminScholarshipItem,
  DuplicatePair,
  ScholarshipAdminStats,
  ScholarshipCandidate,
  ScholarshipChangeLog,
  ScholarshipReviewItem,
  ScholarshipSyncLog,
  ScholarshipWritePayload,
} from "@/types/scholarship";
import { ScholarshipApplicationBadge, ScholarshipProgramBadge } from "../ScholarshipBadges";
import { ScholarshipEditorModal } from "./ScholarshipEditorModal";

type Tab = "records" | "candidates" | "review" | "duplicates" | "deadlines" | "history";
const fmt = (iso: string | null) => (iso ? new Date(iso).toLocaleString("en-PK", { dateStyle: "medium", timeStyle: "short" }) : "—");
const SEV: Record<string, string> = {
  high: "border-danger/20 bg-danger-soft text-danger",
  medium: "border-warning/30 bg-warning-soft text-amber-700",
  low: "border-surface-border bg-page text-ink-muted",
};

export function AdminScholarshipsDashboard({ token, onAuthError }: { token: string; onAuthError: () => void }) {
  const [tab, setTab] = useState<Tab>("records");
  const [stats, setStats] = useState<ScholarshipAdminStats | null>(null);
  const [rows, setRows] = useState<AdminScholarshipItem[]>([]);
  const [candidates, setCandidates] = useState<ScholarshipCandidate[]>([]);
  const [reviews, setReviews] = useState<ScholarshipReviewItem[]>([]);
  const [dups, setDups] = useState<DuplicatePair[]>([]);
  const [changes, setChanges] = useState<ScholarshipChangeLog[]>([]);
  const [syncs, setSyncs] = useState<ScholarshipSyncLog[]>([]);
  const [selected, setSelected] = useState<number[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [editor, setEditor] = useState<{ open: boolean; s: AdminScholarshipDetail | null }>({ open: false, s: null });

  const fail = useCallback((err: unknown) => {
    const st = typeof err === "object" && err && "status" in err ? (err as { status: number }).status : 0;
    if (st === 401) return onAuthError();
    setError(err instanceof Error ? err.message : "Request failed.");
  }, [onAuthError]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [a, b, c, d, e, f, g] = await Promise.all([
        api.stats(token), api.list(token), api.candidates(token), api.reviewItems(token),
        api.duplicates(token), api.changeLogs(token), api.syncLogs(token),
      ]);
      setStats(a); setRows(b); setCandidates(c); setReviews(d); setDups(e); setChanges(f); setSyncs(g);
    } catch (err) {
      fail(err);
    } finally {
      setLoading(false);
    }
  }, [token, fail]);

  useEffect(() => { load(); }, [load]);

  const act = async (fn: () => Promise<unknown>, msg: string) => {
    setNotice(null);
    try {
      await fn();
      setNotice(msg);
      setSelected([]);
      await load();
    } catch (err) {
      fail(err);
    }
  };

  const filtered = useMemo(() => {
    const q = query.toLowerCase().trim();
    return q ? rows.filter((r) => `${r.name} ${r.provider} ${r.country}`.toLowerCase().includes(q)) : rows;
  }, [rows, query]);

  const deadlines = useMemo(() => rows.filter((r) => r.deadline && r.days_remaining !== null && r.days_remaining >= 0)
    .sort((a, b) => (a.days_remaining ?? 0) - (b.days_remaining ?? 0)), [rows]);

  const save = async (payload: ScholarshipWritePayload) => {
    if (editor.s) await api.update(token, editor.s.id, payload);
    else await api.create(token, payload);
    setNotice(editor.s ? "Scholarship updated." : "Scholarship created.");
    await load();
  };

  const openEditor = async (id: number | null) => {
    if (id === null) return setEditor({ open: true, s: null });
    try { setEditor({ open: true, s: await api.get(token, id) }); } catch (err) { fail(err); }
  };

  const tabs: [Tab, string, typeof ListChecks, number?][] = [
    ["records", "Scholarships", ListChecks],
    ["candidates", "Discovered", Inbox, stats?.pending_candidates],
    ["review", "Review queue", AlertTriangle, stats?.open_review_items],
    ["duplicates", "Duplicates", Copy, dups.length],
    ["deadlines", "Deadlines", CalendarClock, stats?.deadlines_next_30_days],
    ["history", "Update history", History],
  ];

  return (
    <div className="space-y-5">
      {stats && (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-6">
          {[["Total", stats.total], ["Active", stats.by_program_status.Active ?? 0], ["Pending verification", stats.by_program_status["Verification Pending"] ?? 0],
            ["Open now", stats.by_application_status.Open ?? 0], ["Awaiting approval", stats.pending_candidates], ["High severity", stats.high_severity_review_items]]
            .map(([l, v]) => (
              <div key={l} className="rounded-2xl border border-surface-border bg-white p-4 shadow-soft">
                <p className="text-xs font-semibold uppercase tracking-wider text-ink-muted">{l}</p>
                <p className="mt-1 text-2xl font-black text-navy">{v}</p>
              </div>
            ))}
        </div>
      )}
      {stats && <p className="text-xs text-ink-subtle">Semantic model: {stats.embedding_model}</p>}
      {error && <div className="rounded-2xl border border-danger/30 bg-danger-soft p-4 text-sm text-danger">{error}</div>}
      {notice && <div className="rounded-2xl border border-success/20 bg-success-soft p-4 text-sm text-success">{notice}</div>}

      <div className="flex flex-wrap items-center gap-1 rounded-2xl border border-surface-border bg-page p-1.5">
        {tabs.map(([id, label, Icon, n]) => (
          <button key={id} type="button" onClick={() => { setTab(id); setSelected([]); }}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-semibold transition ${tab === id ? "bg-navy text-white shadow-soft" : "text-ink-muted hover:bg-white hover:text-navy"}`}>
            <Icon className="h-4 w-4" /> {label}
            {n ? <span className={`rounded-full px-1.5 text-xs ${tab === id ? "bg-white/20" : "bg-brand-100 text-brand-700"}`}>{n}</span> : null}
          </button>
        ))}
        <Button type="button" variant="ghost" size="sm" onClick={load} className="ml-auto gap-1.5">
          <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} /> Refresh
        </Button>
      </div>

      {tab === "records" && (
        <section className="space-y-4 rounded-2xl border border-surface-border bg-white p-5 shadow-card">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Filter by name, provider or country"
              className="w-full max-w-sm rounded-xl border border-surface-border px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-200" />
            <Button type="button" size="sm" onClick={() => openEditor(null)} className="gap-1.5"><Plus className="h-4 w-4" /> Add scholarship</Button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[960px] text-left text-sm">
              <thead className="border-b border-surface-border text-xs uppercase tracking-wider text-ink-muted">
                <tr><th className="py-2 pr-3">Scholarship</th><th className="pr-3">Country</th><th className="pr-3">Status</th><th className="pr-3">Deadline</th><th className="pr-3">Verified</th><th className="pr-3">Last check</th><th className="text-right">Actions</th></tr>
              </thead>
              <tbody className="divide-y divide-surface-border/70">
                {filtered.map((r) => (
                  <tr key={r.id} className={r.is_active ? "" : "opacity-50"}>
                    <td className="py-3 pr-3">
                      <Link href={`/scholarships/${r.slug}`} className="font-semibold text-navy hover:text-brand-600">{r.name}</Link>
                      <p className="text-xs text-ink-muted">{r.provider}</p>
                      {r.open_review_items > 0 && <p className="text-xs font-semibold text-amber-700">{r.open_review_items} open review item(s)</p>}
                      {!r.is_active && <p className="text-xs font-semibold text-danger">Hidden</p>}
                    </td>
                    <td className="pr-3 text-xs">{r.country}</td>
                    <td className="space-y-1 pr-3"><ScholarshipProgramBadge status={r.program_status} /><div><ScholarshipApplicationBadge status={r.application_status} /></div></td>
                    <td className="pr-3 text-xs">{r.deadline ?? "—"}</td>
                    <td className="pr-3 text-xs">{formatVerifiedDate(r.last_verified_at) ?? "—"}</td>
                    <td className="pr-3 text-xs">{fmt(r.last_checked_at)}{r.last_http_status ? <span className={r.last_http_status < 400 ? " text-success" : " text-danger"}> ({r.last_http_status})</span> : null}</td>
                    <td className="text-right">
                      <div className="flex justify-end gap-1">
                        <Button type="button" variant="ghost" size="sm" aria-label="Edit" onClick={() => openEditor(r.id)}><Pencil className="h-4 w-4" /></Button>
                        <Button type="button" variant="outline" size="sm" onClick={() => {
                          const note = window.prompt("Verification note (official page checked, what was confirmed):");
                          if (note !== null) act(() => api.verify(token, r.id, note), `${r.name} verified.`);
                        }}>Verify</Button>
                        {r.program_status !== "Expired" && (
                          <Button type="button" variant="ghost" size="sm" onClick={() => window.confirm(`Mark "${r.name}" as a discontinued programme? (Use only when the provider has ended it, not when a round closes.)`) && act(() => api.action(token, r.id, "expire"), "Marked as discontinued.")}>Expire</Button>
                        )}
                        <Button type="button" variant="ghost" size="sm" aria-label={r.is_active ? "Hide" : "Show"} onClick={() => act(() => api.action(token, r.id, r.is_active ? "deactivate" : "activate"), r.is_active ? "Hidden from students." : "Visible again.")}>
                          <Power className={`h-4 w-4 ${r.is_active ? "text-danger" : "text-success"}`} />
                        </Button>
                        <Button type="button" variant="ghost" size="sm" aria-label="Delete" onClick={() => window.confirm(`Permanently delete "${r.name}" and its history?`) && act(() => api.remove(token, r.id), "Deleted.")}>
                          <Trash2 className="h-4 w-4 text-danger" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {tab === "candidates" && (
        <section className="space-y-3 rounded-2xl border border-surface-border bg-white p-5 shadow-card">
          <p className="text-sm text-ink-muted">
            Programmes found by the weekly collector on official listings. Approving publishes them as <strong>Verification Pending</strong> (official
            link confirmed, details not yet verified). Likely duplicates are rejected automatically on approval.
          </p>
          <div className="flex flex-wrap gap-2">
            <Button type="button" size="sm" disabled={!candidates.length} onClick={() => setSelected(selected.length === candidates.length ? [] : candidates.map((c) => c.id))}>
              {selected.length === candidates.length && candidates.length ? "Clear selection" : "Select all"}
            </Button>
            <Button type="button" size="sm" variant="outline" disabled={!selected.length} onClick={() => act(() => api.approve(token, selected), `${selected.length} candidate(s) processed.`)}>
              Approve selected ({selected.length})
            </Button>
            <Button type="button" size="sm" variant="ghost" disabled={!selected.length} onClick={() => act(() => api.reject(token, selected, "Rejected by admin"), "Rejected.")}>
              Reject selected
            </Button>
          </div>
          {candidates.length === 0 ? <p className="text-sm text-ink-muted">No pending candidates. Run an update from “Update history”.</p> : (
            <ul className="divide-y divide-surface-border/70">
              {candidates.map((c) => (
                <li key={c.id} className="flex items-start gap-3 py-2.5 text-sm">
                  <input type="checkbox" aria-label={`Select ${c.name}`} checked={selected.includes(c.id)}
                    onChange={(e) => setSelected((s) => (e.target.checked ? [...s, c.id] : s.filter((x) => x !== c.id)))} className="mt-1" />
                  <div className="min-w-0 flex-1">
                    <p className="font-semibold text-navy">{c.name}</p>
                    <p className="text-xs text-ink-muted">{c.source.replace(/_/g, " ")} · <a href={c.url} target="_blank" rel="noopener noreferrer" className="break-all text-brand-700 hover:underline">{c.url}</a></p>
                    {c.duplicate_of_id && <p className="text-xs font-semibold text-amber-700">Possible duplicate of scholarship #{c.duplicate_of_id}</p>}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      {tab === "review" && (
        <section className="space-y-3">
          {reviews.length === 0 ? <p className="rounded-2xl border border-surface-border bg-white p-8 text-center text-sm text-ink-muted">Nothing to review.</p> :
            reviews.map((r) => (
              <article key={r.id} className="flex flex-wrap items-start justify-between gap-3 rounded-2xl border border-surface-border bg-white p-5 shadow-soft">
                <div className="min-w-0 flex-1 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className={`rounded-full border px-2 py-0.5 text-xs font-semibold uppercase ${SEV[r.severity]}`}>{r.severity}</span>
                    <span className="text-xs font-semibold text-ink-muted">{r.kind.replace(/_/g, " ")}</span>
                    <span className="text-xs text-ink-subtle">{fmt(r.created_at)}</span>
                  </div>
                  <p className="font-semibold text-navy">{r.scholarship_name ?? "General"}</p>
                  <p className="text-sm text-ink">{r.message}</p>
                  {r.source_url && <a href={r.source_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 break-all text-xs text-brand-700 hover:underline">{r.source_url} <ExternalLink className="h-3 w-3" /></a>}
                </div>
                <div className="flex gap-2">
                  {r.scholarship_id && <Button type="button" size="sm" variant="outline" onClick={() => openEditor(r.scholarship_id!)}>Edit</Button>}
                  <Button type="button" size="sm" onClick={() => act(() => api.resolveItem(token, r.id, "resolved", window.prompt("Resolution note:") ?? undefined), "Resolved.")}>Resolve</Button>
                  <Button type="button" size="sm" variant="ghost" onClick={() => act(() => api.resolveItem(token, r.id, "dismissed"), "Dismissed.")}>Dismiss</Button>
                </div>
              </article>
            ))}
        </section>
      )}

      {tab === "duplicates" && (
        <section className="space-y-3">
          {dups.length === 0 ? <p className="rounded-2xl border border-surface-border bg-white p-8 text-center text-sm text-ink-muted"><CheckCircle2 className="mx-auto mb-2 h-6 w-6 text-success" />No likely duplicates.</p> :
            dups.map((d) => (
              <article key={`${d.a.id}-${d.b.id}`} className="rounded-2xl border border-surface-border bg-white p-5 shadow-soft">
                <p className="text-xs font-semibold text-ink-muted">Similarity {Math.round(d.similarity * 100)}%</p>
                <div className="mt-2 grid grid-cols-1 gap-3 md:grid-cols-2">
                  {[d.a, d.b].map((x, i) => {
                    const other = i === 0 ? d.b : d.a;
                    return (
                      <div key={x.id} className="rounded-xl border border-surface-border p-3 text-sm">
                        <p className="font-semibold text-navy">#{x.id} {x.name}</p>
                        <p className="text-xs text-ink-muted">{x.provider} · {x.program_status}</p>
                        <Button type="button" size="sm" variant="outline" className="mt-2"
                          onClick={() => window.confirm(`Keep #${x.id} and delete #${other.id}?`) && act(() => api.merge(token, x.id, other.id), "Duplicate removed.")}>
                          Keep this, delete other
                        </Button>
                      </div>
                    );
                  })}
                </div>
              </article>
            ))}
        </section>
      )}

      {tab === "deadlines" && (
        <section className="rounded-2xl border border-surface-border bg-white p-5 shadow-card">
          <div className="flex items-center justify-between gap-2">
            <h2 className="font-bold text-navy">Upcoming verified deadlines</h2>
            <Button type="button" size="sm" variant="outline" onClick={() => act(async () => {
              const r = await api.applyDateRules(token);
              setNotice(`${r.updated} status change(s) applied.`);
            }, "Date rules applied.")}>Apply date rules now</Button>
          </div>
          <ul className="mt-3 divide-y divide-surface-border/70 text-sm">
            {deadlines.length === 0 ? <li className="py-2 text-ink-muted">No upcoming deadlines.</li> : deadlines.map((r) => (
              <li key={r.id} className="flex justify-between gap-3 py-2">
                <span className="font-medium text-navy">{r.name}</span>
                <span className={`shrink-0 ${(r.days_remaining ?? 99) <= 7 ? "font-semibold text-amber-700" : "text-ink-muted"}`}>{r.deadline} · {r.days_remaining} days</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {tab === "history" && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <section className="space-y-3 rounded-2xl border border-surface-border bg-white p-5 shadow-card">
            <div className="flex items-center justify-between">
              <h2 className="font-bold text-navy">Data collection runs</h2>
              <Button type="button" size="sm" className="gap-1.5" onClick={() => act(() => api.runSync(token), "Update started — takes a few minutes. Refresh to see progress.")}>
                <RefreshCw className="h-4 w-4" /> Run now
              </Button>
            </div>
            <ul className="divide-y divide-surface-border/70 text-sm">
              {syncs.length === 0 ? <li className="py-2 text-ink-muted">No runs yet.</li> : syncs.map((l) => (
                <li key={l.id} className="py-2.5">
                  <div className="flex justify-between"><span className="font-semibold text-navy">{fmt(l.started_at)} <span className="text-xs font-normal text-ink-muted">({l.trigger})</span></span>
                    <span className={`text-xs font-semibold ${l.status === "success" ? "text-success" : l.status === "running" ? "text-brand-600" : "text-amber-700"}`}>{l.status}</span></div>
                  <p className="text-xs text-ink-muted">{l.checked} checked · {l.changed} changed · {l.status_updates} status updates · {l.failures} errors · {l.candidates_found} discovered · {l.review_items_created} flagged</p>
                  {l.error_message && <p className="text-xs text-danger">{l.error_message}</p>}
                  {l.log?.length ? <details className="text-xs text-ink-subtle"><summary className="cursor-pointer">Log ({l.log.length})</summary><ul className="mt-1 space-y-0.5">{l.log.map((x, i) => <li key={i}>{x}</li>)}</ul></details> : null}
                </li>
              ))}
            </ul>
          </section>
          <section className="space-y-3 rounded-2xl border border-surface-border bg-white p-5 shadow-card">
            <h2 className="font-bold text-navy">Change log</h2>
            <ul className="max-h-[600px] divide-y divide-surface-border/70 overflow-y-auto text-sm">
              {changes.map((c) => (
                <li key={c.id} className="py-2.5">
                  <div className="flex justify-between gap-2"><span className="font-semibold text-navy">{c.scholarship_name}</span><span className="shrink-0 text-xs text-ink-subtle">{fmt(c.created_at)}</span></div>
                  <p className="text-xs text-ink-muted"><strong>{c.actor}</strong> · {c.action.replace(/_/g, " ")}{c.changes ? ` · ${Object.keys(c.changes).join(", ")}` : ""}</p>
                  {c.note && <p className="text-xs text-ink-subtle">{c.note}</p>}
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}

      <ScholarshipEditorModal isOpen={editor.open} scholarship={editor.s} onClose={() => setEditor({ open: false, s: null })} onSubmit={save} />
    </div>
  );
}
