"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { LogOut, ShieldCheck } from "lucide-react";
import { useAuth } from "@/components/auth/AuthProvider";
import { RequireAuth } from "@/components/auth/RequireAuth";
import { AdminUsersPanel } from "@/components/auth/admin/AdminUsersPanel";
import { Button } from "@/components/common/Button";
import { AdminScholarshipsDashboard } from "@/components/scholarships/admin/AdminScholarshipsDashboard";
import { AdminSchemesDashboard } from "@/components/schemes/admin/AdminSchemesDashboard";

const MODULES = [
  { id: "schemes", label: "Government Schemes" },
  { id: "scholarships", label: "Scholarships" },
  { id: "users", label: "Users" },
] as const;
type ModuleId = (typeof MODULES)[number]["id"];

function AdminConsole() {
  const router = useRouter();
  const { user, logout, refresh } = useAuth();
  const [module, setModule] = useState<ModuleId>("schemes");

  const signOut = async () => {
    await logout();
    router.replace("/admin/login?notice=logout");
  };
  // A 401/403 from a dashboard means the session ended: re-check so the guard redirects to login.
  const onAuthError = () => void refresh();

  return (
    <main className="min-h-screen bg-page pb-20 pt-6 sm:pt-8 lg:pt-10">
      <div className="container-page space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="flex items-center gap-2 text-sm text-ink-muted">
            <ShieldCheck className="h-4 w-4 text-brand-700" aria-hidden />
            Signed in as <strong className="text-navy">{user?.full_name}</strong> (administrator)
          </p>
          <div className="flex gap-2">
            <Button href="/profile" variant="ghost" size="sm">Profile & security</Button>
            <Button type="button" variant="outline" size="sm" onClick={signOut}>
              <LogOut className="mr-2 h-4 w-4" aria-hidden />Log out
            </Button>
          </div>
        </div>

        <div className="flex flex-wrap gap-1 rounded-2xl border border-surface-border bg-white p-1.5 shadow-soft" role="tablist" aria-label="Admin module">
          {MODULES.map((m) => (
            <button key={m.id} type="button" role="tab" aria-selected={module === m.id} onClick={() => setModule(m.id)}
              className={`rounded-xl px-5 py-2 text-sm font-semibold transition ${module === m.id ? "bg-brand-600 text-white shadow-soft" : "text-ink-muted hover:bg-page hover:text-navy"}`}>
              {m.label}
            </button>
          ))}
        </div>

        {module === "schemes" ? <AdminSchemesDashboard onAuthError={onAuthError} /> : null}
        {module === "scholarships" ? (
          <div className="space-y-4">
            <h1 className="text-3xl font-black tracking-tight text-navy">Scholarships</h1>
            <AdminScholarshipsDashboard onAuthError={onAuthError} />
          </div>
        ) : null}
        {module === "users" ? <AdminUsersPanel /> : null}
      </div>
    </main>
  );
}

export default function AdminPage() {
  return (
    <RequireAuth role="admin">
      <AdminConsole />
    </RequireAuth>
  );
}
