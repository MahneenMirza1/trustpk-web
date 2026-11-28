"use client";

import { useEffect, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";
import { useAuth } from "./AuthProvider";
import type { Role } from "@/types/auth";

/**
 * Client-side route guard for a better UX (redirects instead of showing errors).
 * It is NOT the security control: the backend rejects every unauthorised request on its own.
 */
export function RequireAuth({ role, children }: { role: Role | Role[]; children: ReactNode }) {
  const { user, loading } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const roles = Array.isArray(role) ? role : [role];
  const loginPath = roles.length === 1 && roles[0] === "admin" ? "/admin/login" : "/login";
  const allowed = user !== null && roles.includes(user.role);

  useEffect(() => {
    if (loading || allowed) return;
    if (user) {
      router.replace(user.role === "admin" ? "/admin" : "/dashboard");
    } else {
      router.replace(`${loginPath}?next=${encodeURIComponent(pathname)}`);
    }
  }, [loading, allowed, user, router, loginPath, pathname]);

  if (!allowed) {
    return (
      <div className="flex min-h-[50vh] items-center justify-center" role="status" aria-live="polite">
        <Loader2 className="h-6 w-6 animate-spin text-brand-600" aria-hidden />
        <span className="sr-only">Checking your session...</span>
      </div>
    );
  }
  return <>{children}</>;
}

/** Only allow same-site relative redirects, so ?next= cannot send users to another website. */
export function safeNext(next: string | null, fallback: string): string {
  return next && next.startsWith("/") && !next.startsWith("//") && !next.startsWith("/\\") ? next : fallback;
}
