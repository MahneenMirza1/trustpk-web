import type { Metadata } from "next";
import { ChangePasswordForm, ProfileForm, SessionsPanel } from "@/components/auth/AccountPanels";
import { RequireAuth } from "@/components/auth/RequireAuth";

export const metadata: Metadata = { title: "Profile & security" };

export default function Page() {
  return (
    <RequireAuth role={["user", "admin"]}>
      <main className="min-h-screen bg-page pb-20 pt-6 sm:pt-10">
        <div className="container-page space-y-6">
          <div>
            <p className="text-sm font-medium text-brand-700">Account</p>
            <h1 className="text-3xl font-black tracking-tight text-navy">Profile & security</h1>
          </div>
          <div className="grid gap-6 lg:grid-cols-2">
            <ProfileForm />
            <ChangePasswordForm />
          </div>
          <SessionsPanel />
        </div>
      </main>
    </RequireAuth>
  );
}
