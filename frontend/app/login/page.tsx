import { Suspense } from "react";
import { LoginForm } from "@/components/auth/LoginForm";

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="container-page py-24 text-center text-sm text-ink-muted">Loading…</div>}>
      <LoginForm />
    </Suspense>
  );
}
