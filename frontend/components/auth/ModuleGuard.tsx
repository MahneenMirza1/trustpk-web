"use client";

import { useEffect, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { isProtectedPath } from "@/lib/auth";
import { useAuth } from "./AuthProvider";

export function ModuleGuard({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, loading } = useAuth();
  const locked = isProtectedPath(pathname);

  useEffect(() => {
    if (!locked || loading || user) return;
    const next = encodeURIComponent(pathname);
    router.replace(`/login?next=${next}`);
  }, [locked, loading, user, pathname, router]);

  if (!locked) return children;

  if (loading || !user) {
    return (
      <div className="container-page py-24 text-center text-sm text-ink-muted">
        Checking your account…
      </div>
    );
  }

  return children;
}
