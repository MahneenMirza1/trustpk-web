"use client";

import Link from "next/link";
import { Briefcase, GraduationCap, Landmark, School, ShieldCheck, UserRound } from "lucide-react";
import { Badge } from "@/components/common/Badge";
import { Button } from "@/components/common/Button";
import { Card } from "@/components/common/Card";
import { useAuth } from "./AuthProvider";
import { formatDate } from "./AccountPanels";

const MODULES = [
  { href: "/scholarships", label: "Scholarships", text: "Matches, saved scholarships and deadlines", icon: GraduationCap },
  { href: "/jobs", label: "Government jobs", text: "Verified vacancies from official portals", icon: Briefcase },
  { href: "/schemes", label: "Government schemes", text: "Programmes you may be eligible for", icon: Landmark },
  { href: "/universities", label: "Universities", text: "HEC status, merit and admissions", icon: School },
];

export function UserDashboard() {
  const { user } = useAuth();
  if (!user) return null;
  return (
    <main className="min-h-screen bg-page pb-20 pt-6 sm:pt-10">
      <div className="container-page space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-sm font-medium text-brand-700">Dashboard</p>
            <h1 className="text-3xl font-black tracking-tight text-navy">Welcome, {user.full_name.split(" ")[0]}</h1>
          </div>
          <Button href="/profile" variant="outline" size="sm"><UserRound className="mr-2 h-4 w-4" aria-hidden />Profile & security</Button>
        </div>

        <div className="grid gap-6 lg:grid-cols-3">
          <Card className="lg:col-span-1">
            <h2 className="text-lg font-bold text-navy">Your account</h2>
            <dl className="mt-4 space-y-3 text-sm">
              <div><dt className="text-ink-muted">Email</dt><dd className="font-medium text-navy break-all">{user.email}</dd></div>
              <div><dt className="text-ink-muted">Status</dt>
                <dd className="mt-0.5"><Badge variant="success"><ShieldCheck className="mr-1 h-3.5 w-3.5" aria-hidden />Verified</Badge></dd></div>
              <div><dt className="text-ink-muted">Member since</dt><dd className="font-medium text-navy">{formatDate(user.created_at)}</dd></div>
              <div><dt className="text-ink-muted">Last login</dt><dd className="font-medium text-navy">{formatDate(user.last_login_at)}</dd></div>
            </dl>
          </Card>

          <div className="grid gap-4 sm:grid-cols-2 lg:col-span-2">
            {MODULES.map(({ href, label, text, icon: Icon }) => (
              <Link key={href} href={href}
                className="group rounded-2xl border border-surface-border bg-white p-5 shadow-soft transition hover:-translate-y-0.5 hover:border-brand-200 hover:shadow-elevated">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-700"><Icon className="h-5 w-5" aria-hidden /></span>
                <h3 className="mt-3 font-bold text-navy group-hover:text-brand-700">{label}</h3>
                <p className="mt-1 text-sm text-ink-muted">{text}</p>
              </Link>
            ))}
          </div>
        </div>
      </div>
    </main>
  );
}
