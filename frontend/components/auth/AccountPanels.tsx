"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { Laptop, LogOut, UserRound } from "lucide-react";
import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";
import { Input } from "@/components/common/Input";
import { PasswordInput } from "@/components/common/PasswordInput";
import { authApi, passwordProblem } from "@/services/authApi";
import type { SessionInfo } from "@/types/auth";
import { useAuth } from "./AuthProvider";
import { FormAlert, errorMessage } from "./AuthShell";

type Status = { kind: "error" | "success"; text: string } | null;

export function formatDate(value: string | null): string {
  return value ? new Date(value).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) : "—";
}

export function ProfileForm() {
  const { user, setUser } = useAuth();
  const [name, setName] = useState(user?.full_name ?? "");
  const [status, setStatus] = useState<Status>(null);
  const [saving, setSaving] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setStatus(null);
    try {
      setUser(await authApi.updateProfile(name.trim()));
      setStatus({ kind: "success", text: "Profile updated." });
    } catch (err) {
      setStatus({ kind: "error", text: errorMessage(err) });
    } finally {
      setSaving(false);
    }
  };

  return (
    <Card>
      <h2 className="flex items-center gap-2 text-lg font-bold text-navy"><UserRound className="h-5 w-5" aria-hidden />Profile</h2>
      <form onSubmit={submit} className="mt-4 space-y-4">
        {status ? <FormAlert kind={status.kind}>{status.text}</FormAlert> : null}
        <Input label="Email" name="email" value={user?.email ?? ""} disabled hint="Your email cannot be changed." />
        <Input label="Full name" name="full_name" autoComplete="name" maxLength={100} required
          value={name} onChange={(e) => setName(e.target.value)} />
        <Button type="submit" loading={saving} disabled={name.trim().length < 2 || name.trim() === user?.full_name}>
          Save changes
        </Button>
      </form>
    </Card>
  );
}

export function ChangePasswordForm() {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [status, setStatus] = useState<Status>(null);
  const [saving, setSaving] = useState(false);
  const problem = next ? passwordProblem(next) ?? undefined : undefined;
  const mismatch = confirm && confirm !== next ? "Passwords do not match." : undefined;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (problem || mismatch) return;
    setSaving(true);
    setStatus(null);
    try {
      setStatus({ kind: "success", text: (await authApi.changePassword(current, next)).message });
      setCurrent("");
      setNext("");
      setConfirm("");
    } catch (err) {
      setStatus({ kind: "error", text: errorMessage(err) });
    } finally {
      setSaving(false);
    }
  };

  return (
    <Card>
      <h2 className="text-lg font-bold text-navy">Change password</h2>
      <form onSubmit={submit} className="mt-4 space-y-4">
        {status ? <FormAlert kind={status.kind}>{status.text}</FormAlert> : null}
        <PasswordInput label="Current password" name="current-password" autoComplete="current-password"
          maxLength={128} value={current} onChange={(e) => setCurrent(e.target.value)} />
        <PasswordInput label="New password" name="new-password" autoComplete="new-password" maxLength={128}
          value={next} onChange={(e) => setNext(e.target.value)} hint="At least 8 characters, with a letter and a number."
          error={problem} />
        <PasswordInput label="Confirm new password" name="confirm-password" autoComplete="new-password"
          maxLength={128} value={confirm} onChange={(e) => setConfirm(e.target.value)} error={mismatch} />
        <Button type="submit" loading={saving} disabled={!current || !next || Boolean(problem) || confirm !== next}>
          Update password
        </Button>
      </form>
    </Card>
  );
}

export function SessionsPanel() {
  const router = useRouter();
  const { user, setUser } = useAuth();
  const [sessions, setSessions] = useState<SessionInfo[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      setSessions(await authApi.sessions());
    } catch (err) {
      setError(errorMessage(err));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const logoutAll = async () => {
    setBusy(true);
    try {
      await authApi.logoutAll();
      const portal = user?.role === "admin" ? "/admin/login" : "/login";
      setUser(null);
      router.replace(`${portal}?notice=logout`);
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
    }
  };

  return (
    <Card>
      <h2 className="flex items-center gap-2 text-lg font-bold text-navy"><Laptop className="h-5 w-5" aria-hidden />Active sessions</h2>
      <p className="mt-1 text-sm text-ink-muted">Devices currently logged in to your account.</p>
      {error ? <div className="mt-3"><FormAlert kind="error">{error}</FormAlert></div> : null}
      <ul className="mt-4 divide-y divide-surface-border">
        {sessions === null ? <li className="py-3 text-sm text-ink-muted">Loading...</li> : null}
        {sessions?.map((s) => (
          <li key={s.id} className="flex flex-col gap-0.5 py-3 text-sm">
            <span className="font-medium text-navy">
              {s.user_agent ? s.user_agent.slice(0, 80) : "Unknown device"}
              {s.current ? <span className="ml-2 rounded-full bg-success-soft px-2 py-0.5 text-xs font-semibold text-success">This device</span> : null}
            </span>
            <span className="text-ink-muted">IP {s.ip_address ?? "unknown"} · last active {formatDate(s.last_seen_at)}</span>
          </li>
        ))}
      </ul>
      <Button type="button" variant="outline" className="mt-4" loading={busy} onClick={logoutAll}>
        <LogOut className="mr-2 h-4 w-4" aria-hidden />Log out of all devices
      </Button>
    </Card>
  );
}
