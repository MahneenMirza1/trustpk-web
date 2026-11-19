"use client";

import { useEffect, useState } from "react";
import { KeyRound, ShieldCheck } from "lucide-react";
import { Button } from "@/components/common/Button";
import { AdminScholarshipsDashboard } from "@/components/scholarships/admin/AdminScholarshipsDashboard";
import { AdminSchemesDashboard } from "@/components/schemes/admin/AdminSchemesDashboard";
import { adminApi } from "@/services/schemesApi";

// Session-only storage: the token is cleared when the browser tab closes.
const TOKEN_KEY = "trustpk.admin.token";

export default function AdminPage() {
  const [token, setToken] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [checking, setChecking] = useState(false);
  const [module, setModule] = useState<"schemes" | "scholarships">("schemes");

  useEffect(() => {
    setToken(sessionStorage.getItem(TOKEN_KEY));
  }, []);

  const signIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setChecking(true);
    setError(null);
    try {
      await adminApi.stats(input.trim());
      sessionStorage.setItem(TOKEN_KEY, input.trim());
      setToken(input.trim());
      setInput("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign-in failed.");
    } finally {
      setChecking(false);
    }
  };

  const signOut = () => {
    sessionStorage.removeItem(TOKEN_KEY);
    setToken(null);
  };

  return (
    <main className="min-h-screen bg-page pb-20 pt-6 sm:pt-8 lg:pt-10">
      <div className="container-page">
        {token ? (
          <div className="space-y-6">
            <div className="flex flex-wrap gap-1 rounded-2xl border border-surface-border bg-white p-1.5 shadow-soft" role="tablist" aria-label="Admin module">
              {(["schemes", "scholarships"] as const).map((m) => (
                <button key={m} type="button" role="tab" aria-selected={module === m} onClick={() => setModule(m)}
                  className={`rounded-xl px-5 py-2 text-sm font-semibold capitalize transition ${module === m ? "bg-brand-600 text-white shadow-soft" : "text-ink-muted hover:bg-page hover:text-navy"}`}>
                  {m === "schemes" ? "Government Schemes" : "Scholarships"}
                </button>
              ))}
            </div>
            {module === "schemes" ? (
              <AdminSchemesDashboard token={token} onLogout={signOut} />
            ) : (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h1 className="text-3xl font-black tracking-tight text-navy">Scholarships</h1>
                  <Button type="button" variant="ghost" size="sm" onClick={signOut}>Sign out</Button>
                </div>
                <AdminScholarshipsDashboard token={token} onAuthError={signOut} />
              </div>
            )}
          </div>
        ) : (
          <div className="mx-auto max-w-md rounded-3xl border border-surface-border bg-white p-8 shadow-card">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-100 text-brand-700">
              <ShieldCheck className="h-6 w-6" />
            </div>
            <h1 className="mt-4 text-2xl font-bold text-navy">Admin sign-in</h1>
            <p className="mt-1 text-sm text-ink-muted">
              Enter the admin token configured as <code className="rounded bg-page px-1">ADMIN_API_TOKEN</code> on the backend.
            </p>
            <form onSubmit={signIn} className="mt-6 space-y-4">
              <div className="relative">
                <KeyRound className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-subtle" />
                <input
                  type="password"
                  autoComplete="off"
                  required
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder="Admin token"
                  className="w-full rounded-xl border border-surface-border py-2.5 pl-9 pr-3 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-200"
                />
              </div>
              {error && <p className="text-sm text-danger">{error}</p>}
              <Button type="submit" loading={checking} className="w-full">
                Sign in
              </Button>
            </form>
          </div>
        )}
      </div>
    </main>
  );
}
