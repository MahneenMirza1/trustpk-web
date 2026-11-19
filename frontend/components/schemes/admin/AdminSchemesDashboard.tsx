"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  History,
  ListChecks,
  LogOut,
  Pencil,
  Plus,
  Power,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { Button } from "@/components/common/Button";
import { adminApi } from "@/services/schemesApi";
import type {
  AdminSchemeDetail,
  AdminSchemeItem,
  AdminStats,
  ChangeLog,
  ReviewItem,
  SchemeWritePayload,
  SyncLog,
} from "@/types/scheme";
import { ApplicationStatusBadge, ProgramStatusBadge, formatVerifiedDate } from "../SchemeStatusBadges";
import { SchemeEditorModal } from "./SchemeEditorModal";

type Tab = "schemes" | "review" | "history";

const fmtDateTime = (iso: string | null) =>
  iso ? new Date(iso).toLocaleString("en-PK", { dateStyle: "medium", timeStyle: "short" }) : "—";

const SEVERITY_CLS: Record<string, string> = {
  high: "border-danger/20 bg-danger-soft text-danger",
  medium: "border-warning/30 bg-warning-soft text-amber-700",
  low: "border-surface-border bg-page text-ink-muted",
};

export function AdminSchemesDashboard({ token, onLogout }: { token: string; onLogout: () => void }) {
  const [tab, setTab] = useState<Tab>("schemes");
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [schemes, setSchemes] = useState<AdminSchemeItem[]>([]);
  const [reviews, setReviews] = useState<ReviewItem[]>([]);
  const [changeLogs, setChangeLogs] = useState<ChangeLog[]>([]);
  const [syncLogs, setSyncLogs] = useState<SyncLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [editor, setEditor] = useState<{ open: boolean; scheme: AdminSchemeDetail | null }>({ open: false, scheme: null });
  const [busyId, setBusyId] = useState<number | null>(null);

  const fail = useCallback(
    (err: unknown) => {
      const status = typeof err === "object" && err && "status" in err ? (err as { status: number }).status : 0;
      if (status === 401) return onLogout();
      setError(err instanceof Error ? err.message : "Request failed.");
    },
    [onLogout]
  );

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, list, r, c, y] = await Promise.all([
        adminApi.stats(token),
        adminApi.list(token),
        adminApi.reviewItems(token),
        adminApi.changeLogs(token),
        adminApi.syncLogs(token),
      ]);
      setStats(s);
      setSchemes(list);
      setReviews(r);
      setChangeLogs(c);
      setSyncLogs(y);
    } catch (err) {
      fail(err);
    } finally {
      setLoading(false);
    }
  }, [token, fail]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return q
      ? schemes.filter((s) => `${s.name} ${s.department} ${s.region}`.toLowerCase().includes(q))
      : schemes;
  }, [schemes, query]);

  const act = async (id: number, fn: () => Promise<unknown>, message: string) => {
    setBusyId(id);
    setNotice(null);
    try {
      await fn();
      setNotice(message);
      await loadAll();
    } catch (err) {
      fail(err);
    } finally {
      setBusyId(null);
    }
  };

  const openEditor = async (id: number | null) => {
    if (id === null) return setEditor({ open: true, scheme: null });
    try {
      setEditor({ open: true, scheme: await adminApi.get(token, id) });
    } catch (err) {
      fail(err);
    }
  };

  const save = async (payload: SchemeWritePayload) => {
    if (editor.scheme) await adminApi.update(token, editor.scheme.id, payload);
    else await adminApi.create(token, payload);
    setNotice(editor.scheme ? "Scheme updated." : "Scheme created.");
    await loadAll();
  };

  const resolve = async (item: ReviewItem, status: "resolved" | "dismissed") => {
    const note = window.prompt(`${status === "resolved" ? "Resolution" : "Dismissal"} note (optional):`) ?? undefined;
    await act(item.id, () => adminApi.resolveItem(token, item.id, status, note), `Review item ${status}.`);
  };

  const runSync = async () => {
    setNotice(null);
    try {
      const res = await adminApi.runSync(token);
      setNotice(`${res.message} This usually takes a few minutes.`);
    } catch (err) {
      fail(err);
    }
  };

  const tabBtn = (t: Tab, label: string, Icon: typeof ListChecks, count?: number) => (
    <button
      type="button"
      onClick={() => setTab(t)}
      className={[
        "inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-semibold transition",
        tab === t ? "bg-navy text-white shadow-soft" : "text-ink-muted hover:bg-white hover:text-navy",
      ].join(" ")}
    >
      <Icon className="h-4 w-4" />
      {label}
      {count !== undefined && count > 0 && (
        <span className={`rounded-full px-1.5 text-xs ${tab === t ? "bg-white/20" : "bg-brand-100 text-brand-700"}`}>{count}</span>
      )}
    </button>
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-brand-600">
            <ShieldCheck className="h-4 w-4" /> Admin
          </div>
          <h1 className="mt-1 text-3xl font-black tracking-tight text-navy">Government Schemes</h1>
          <p className="mt-1 text-sm text-ink-muted">Add, verify and maintain scheme records. Every change is logged.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button type="button" variant="outline" size="sm" onClick={loadAll} className="gap-1.5">
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} /> Refresh
          </Button>
          <Button type="button" variant="ghost" size="sm" onClick={onLogout} className="gap-1.5">
            <LogOut className="h-4 w-4" /> Sign out
          </Button>
        </div>
      </div>

      {stats && (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
          {[
            ["Total schemes", stats.total],
            ["Active", stats.by_program_status["Active"] ?? 0],
            ["Verification pending", stats.by_program_status["Verification Pending"] ?? 0],
            ["Open review items", stats.open_review_items],
            ["High severity", stats.high_severity_review_items],
          ].map(([label, value]) => (
            <div key={label} className="rounded-2xl border border-surface-border bg-white p-4 shadow-soft">
              <p className="text-xs font-semibold uppercase tracking-wider text-ink-muted">{label}</p>
              <p className="mt-1 text-2xl font-black text-navy">{value}</p>
            </div>
          ))}
        </div>
      )}

      {error && <div className="rounded-2xl border border-danger/30 bg-danger-soft p-4 text-sm text-danger">{error}</div>}
      {notice && <div className="rounded-2xl border border-success/20 bg-success-soft p-4 text-sm text-success">{notice}</div>}

      <div className="flex flex-wrap gap-1 rounded-2xl border border-surface-border bg-page p-1.5">
        {tabBtn("schemes", "Schemes", ListChecks)}
        {tabBtn("review", "Review queue", AlertTriangle, stats?.open_review_items)}
        {tabBtn("history", "Update history", History)}
      </div>

      {tab === "schemes" && (
        <section className="space-y-4 rounded-2xl border border-surface-border bg-white p-5 shadow-card">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filter by name, department or region"
              className="w-full max-w-sm rounded-xl border border-surface-border px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-200"
            />
            <Button type="button" size="sm" onClick={() => openEditor(null)} className="gap-1.5">
              <Plus className="h-4 w-4" /> Add scheme
            </Button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px] text-left text-sm">
              <thead className="border-b border-surface-border text-xs uppercase tracking-wider text-ink-muted">
                <tr>
                  <th className="py-2 pr-3">Scheme</th>
                  <th className="py-2 pr-3">Region</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 pr-3">Verified</th>
                  <th className="py-2 pr-3">Last check</th>
                  <th className="py-2 pr-3">Review</th>
                  <th className="py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-border/70">
                {filtered.map((s) => (
                  <tr key={s.id} className={s.is_active ? "" : "opacity-50"}>
                    <td className="py-3 pr-3">
                      <Link href={`/schemes/${s.slug}`} className="font-semibold text-navy hover:text-brand-600">
                        {s.name}
                      </Link>
                      <p className="text-xs text-ink-muted">{s.department}</p>
                      {!s.is_active && <p className="text-xs font-semibold text-danger">Deactivated</p>}
                    </td>
                    <td className="py-3 pr-3 text-xs">{s.region}</td>
                    <td className="space-y-1 py-3 pr-3">
                      <ProgramStatusBadge status={s.program_status} />
                      <div>
                        <ApplicationStatusBadge status={s.application_status} />
                      </div>
                    </td>
                    <td className="py-3 pr-3 text-xs">{formatVerifiedDate(s.last_verified_at) ?? "—"}</td>
                    <td className="py-3 pr-3 text-xs">
                      {fmtDateTime(s.last_checked_at)}
                      {s.last_http_status && (
                        <span className={`ml-1 font-semibold ${s.last_http_status < 400 ? "text-success" : "text-danger"}`}>
                          ({s.last_http_status})
                        </span>
                      )}
                    </td>
                    <td className="py-3 pr-3 text-xs">
                      {s.open_review_items > 0 ? (
                        <span className="font-semibold text-amber-700">{s.open_review_items} open</span>
                      ) : (
                        <CheckCircle2 className="h-4 w-4 text-success" />
                      )}
                    </td>
                    <td className="py-3 text-right">
                      <div className="flex justify-end gap-1">
                        <Button type="button" variant="ghost" size="sm" onClick={() => openEditor(s.id)} aria-label="Edit">
                          <Pencil className="h-4 w-4" />
                        </Button>
                        <Button
                          type="button"
                          variant="outline"
                          size="sm"
                          disabled={busyId === s.id}
                          onClick={() => {
                            const note = window.prompt("Verification note (source page and what you checked):");
                            if (note !== null) act(s.id, () => adminApi.verify(token, s.id, note), `${s.name} marked verified.`);
                          }}
                        >
                          Verify
                        </Button>
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          disabled={busyId === s.id}
                          aria-label={s.is_active ? "Deactivate" : "Activate"}
                          onClick={() => {
                            if (s.is_active && !window.confirm(`Hide "${s.name}" from citizens?`)) return;
                            act(s.id, () => adminApi.setActive(token, s.id, !s.is_active), s.is_active ? "Scheme deactivated." : "Scheme activated.");
                          }}
                        >
                          <Power className={`h-4 w-4 ${s.is_active ? "text-danger" : "text-success"}`} />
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

      {tab === "review" && (
        <section className="space-y-3">
          {reviews.length === 0 ? (
            <div className="rounded-2xl border border-surface-border bg-white p-8 text-center text-sm text-ink-muted shadow-soft">
              Nothing to review. 🎉
            </div>
          ) : (
            reviews.map((item) => (
              <article key={item.id} className="rounded-2xl border border-surface-border bg-white p-5 shadow-soft">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 flex-1 space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className={`rounded-full border px-2 py-0.5 text-xs font-semibold uppercase ${SEVERITY_CLS[item.severity]}`}>
                        {item.severity}
                      </span>
                      <span className="text-xs font-semibold text-ink-muted">{item.kind.replace(/_/g, " ")}</span>
                      <span className="text-xs text-ink-subtle">{fmtDateTime(item.created_at)}</span>
                    </div>
                    <p className="font-semibold text-navy">{item.scheme_name ?? "New programme discovered"}</p>
                    <p className="text-sm text-ink">{item.message}</p>
                    {item.source_url && (
                      <a
                        href={item.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 break-all text-xs text-brand-700 hover:underline"
                      >
                        {item.source_url} <ExternalLink className="h-3 w-3 shrink-0" />
                      </a>
                    )}
                  </div>
                  <div className="flex gap-2">
                    {item.scheme_id && (
                      <Button type="button" variant="outline" size="sm" onClick={() => openEditor(item.scheme_id!)}>
                        Edit scheme
                      </Button>
                    )}
                    <Button type="button" size="sm" disabled={busyId === item.id} onClick={() => resolve(item, "resolved")}>
                      Resolve
                    </Button>
                    <Button type="button" variant="ghost" size="sm" disabled={busyId === item.id} onClick={() => resolve(item, "dismissed")}>
                      Dismiss
                    </Button>
                  </div>
                </div>
              </article>
            ))
          )}
        </section>
      )}

      {tab === "history" && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <section className="space-y-3 rounded-2xl border border-surface-border bg-white p-5 shadow-card">
            <div className="flex items-center justify-between gap-2">
              <h2 className="font-bold text-navy">Weekly verification runs</h2>
              <Button type="button" size="sm" onClick={runSync} className="gap-1.5">
                <RefreshCw className="h-4 w-4" /> Run now
              </Button>
            </div>
            {syncLogs.length === 0 ? (
              <p className="text-sm text-ink-muted">No runs yet. The first scheduled run starts shortly after the backend boots.</p>
            ) : (
              <ul className="divide-y divide-surface-border/70 text-sm">
                {syncLogs.map((log) => (
                  <li key={log.id} className="py-2.5">
                    <div className="flex justify-between gap-2">
                      <span className="font-semibold text-navy">
                        {fmtDateTime(log.started_at)} <span className="text-xs font-normal text-ink-muted">({log.trigger})</span>
                      </span>
                      <span
                        className={`text-xs font-semibold ${
                          log.status === "success" ? "text-success" : log.status === "running" ? "text-brand-600" : "text-amber-700"
                        }`}
                      >
                        {log.status}
                      </span>
                    </div>
                    <p className="text-xs text-ink-muted">
                      {log.schemes_checked} checked · {log.schemes_changed} changed · {log.status_updates} status updates ·{" "}
                      {log.failures} unreachable · {log.discovered} discovered · {log.review_items_created} flagged
                    </p>
                    {log.error_message && <p className="text-xs text-danger">{log.error_message}</p>}
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="space-y-3 rounded-2xl border border-surface-border bg-white p-5 shadow-card">
            <h2 className="font-bold text-navy">Change log</h2>
            <ul className="max-h-[600px] divide-y divide-surface-border/70 overflow-y-auto text-sm">
              {changeLogs.map((log) => (
                <li key={log.id} className="py-2.5">
                  <div className="flex justify-between gap-2">
                    <span className="font-semibold text-navy">{log.scheme_name}</span>
                    <span className="shrink-0 text-xs text-ink-subtle">{fmtDateTime(log.created_at)}</span>
                  </div>
                  <p className="text-xs text-ink-muted">
                    <strong>{log.actor}</strong> · {log.action.replace(/_/g, " ")}
                    {log.changes && ` · ${Object.keys(log.changes).join(", ")}`}
                  </p>
                  {log.note && <p className="text-xs text-ink-subtle">{log.note}</p>}
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}

      <SchemeEditorModal
        isOpen={editor.open}
        scheme={editor.scheme}
        onClose={() => setEditor({ open: false, scheme: null })}
        onSubmit={save}
      />
    </div>
  );
}
