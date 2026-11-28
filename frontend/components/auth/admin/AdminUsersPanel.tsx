"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Search, Users } from "lucide-react";
import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { adminUsersApi } from "@/services/authApi";
import type { AdminUser, AuthEvent } from "@/types/auth";
import { formatDate } from "../AccountPanels";
import { FormAlert, errorMessage } from "../AuthShell";

/** Accounts and authentication history. Roles cannot be changed here (only via the admin CLI). */
export function AdminUsersPanel() {
  const [users, setUsers] = useState<AdminUser[] | null>(null);
  const [events, setEvents] = useState<AuthEvent[]>([]);
  const [query, setQuery] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = useCallback(async (q = "") => {
    setError(null);
    try {
      const [u, e] = await Promise.all([adminUsersApi.list(q), adminUsersApi.events(50)]);
      setUsers(u);
      setEvents(e);
    } catch (err) {
      setError(errorMessage(err));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const search = (e: FormEvent) => {
    e.preventDefault();
    void load(query.trim());
  };

  const toggle = async (u: AdminUser) => {
    setBusyId(u.id);
    try {
      const updated = await adminUsersApi.setActive(u.id, !u.is_active);
      setUsers((list) => list?.map((x) => (x.id === u.id ? updated : x)) ?? null);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="flex items-center gap-2 text-3xl font-black tracking-tight text-navy"><Users className="h-7 w-7" aria-hidden />Users</h1>
        <form onSubmit={search} className="flex gap-2">
          <label className="sr-only" htmlFor="user-search">Search users</label>
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-subtle" aria-hidden />
            <input id="user-search" value={query} onChange={(e) => setQuery(e.target.value)} maxLength={100}
              placeholder="Name or email" className="h-10 w-56 rounded-xl border border-surface-border bg-white pl-9 pr-3 text-sm focus:border-brand-400 focus:outline-none focus:ring-2 focus:ring-brand-100" />
          </div>
          <Button type="submit" size="sm">Search</Button>
        </form>
      </div>
      {error ? <FormAlert kind="error">{error}</FormAlert> : null}

      <div className="overflow-x-auto rounded-2xl border border-surface-border bg-white shadow-soft">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-page text-xs uppercase tracking-wide text-ink-muted">
            <tr><th className="px-4 py-3">User</th><th className="px-4 py-3">Role</th><th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Last login</th><th className="px-4 py-3">Sessions</th><th className="px-4 py-3" /></tr>
          </thead>
          <tbody className="divide-y divide-surface-border">
            {users === null ? <tr><td className="px-4 py-4 text-ink-muted" colSpan={6}>Loading...</td></tr> : null}
            {users?.length === 0 ? <tr><td className="px-4 py-4 text-ink-muted" colSpan={6}>No users found.</td></tr> : null}
            {users?.map((u) => (
              <tr key={u.id}>
                <td className="px-4 py-3"><div className="font-semibold text-navy">{u.full_name}</div><div className="text-ink-muted">{u.email}</div></td>
                <td className="px-4 py-3"><Badge variant={u.role === "admin" ? "navy" : "neutral"}>{u.role}</Badge></td>
                <td className="px-4 py-3 space-x-1">
                  <Badge variant={u.is_active ? "success" : "danger"}>{u.is_active ? "Active" : "Deactivated"}</Badge>
                  {!u.is_verified ? <Badge variant="warning">Unverified</Badge> : null}
                  {u.locked_until && new Date(u.locked_until) > new Date() ? <Badge variant="warning">Locked</Badge> : null}
                </td>
                <td className="px-4 py-3 text-ink-muted">{formatDate(u.last_login_at)}</td>
                <td className="px-4 py-3 text-ink-muted">{u.active_sessions}</td>
                <td className="px-4 py-3 text-right">
                  {u.role === "user" ? (
                    <Button type="button" size="sm" variant={u.is_active ? "outline" : "secondary"} loading={busyId === u.id} onClick={() => toggle(u)}>
                      {u.is_active ? "Deactivate" : "Activate"}
                    </Button>
                  ) : null}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="rounded-2xl border border-surface-border bg-white p-5 shadow-soft">
        <h2 className="text-lg font-bold text-navy">Recent authentication activity</h2>
        <ul className="mt-3 divide-y divide-surface-border text-sm">
          {events.length === 0 ? <li className="py-2 text-ink-muted">No activity yet.</li> : null}
          {events.map((e) => (
            <li key={e.id} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-2">
              <Badge variant={e.success ? "success" : "danger"}>{e.success ? "OK" : "Failed"}</Badge>
              <span className="font-medium text-navy">{e.event}</span>
              <span className="text-ink-muted">{e.email ?? "—"}</span>
              {e.detail ? <span className="text-ink-subtle">({e.detail})</span> : null}
              <span className="ml-auto text-ink-subtle">{e.ip_address} · {formatDate(e.created_at)}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
