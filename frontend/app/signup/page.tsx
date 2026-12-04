import { Suspense } from "react";
import { SignupForm } from "@/components/auth/SignupForm";

export default function SignupPage() {
  return (
    <Suspense fallback={<div className="container-page py-24 text-center text-sm text-ink-muted">Loading…</div>}>
      <SignupForm />
    </Suspense>
  );
}
