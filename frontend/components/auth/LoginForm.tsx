"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { LogIn, ShieldCheck } from "lucide-react";
import { Button } from "@/components/common/Button";
import { Input } from "@/components/common/Input";
import { PasswordInput } from "@/components/common/PasswordInput";
import { ApiRequestError } from "@/services/api";
import { authApi } from "@/services/authApi";
import { useAuth } from "./AuthProvider";
import { AuthShell, FormAlert, errorMessage } from "./AuthShell";
import { safeNext } from "./RequireAuth";

const NOTICES: Record<string, string> = {
  verified: "Your email is verified. You can now log in.",
  reset: "Your password has been reset. Log in with your new password.",
  logout: "You have been logged out.",
};

/** Login for one portal. Users and administrators have separate pages and backend endpoints. */
export function LoginForm({ portal }: { portal: "user" | "admin" }) {
  const isAdmin = portal === "admin";
  const router = useRouter();
  const params = useSearchParams();
  const { setUser } = useAuth();
  const [email, setEmail] = useState(params.get("email") ?? "");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const notice = NOTICES[params.get("notice") ?? ""];

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const user = await (isAdmin ? authApi.adminLogin : authApi.login)(email.trim(), password);
      setUser(user);
      router.replace(safeNext(params.get("next"), isAdmin ? "/admin" : "/dashboard"));
    } catch (err) {
      if (err instanceof ApiRequestError && err.code === "email_not_verified") {
        router.push(`/verify-email?email=${encodeURIComponent(email.trim())}&resend=1`);
        return;
      }
      setError(errorMessage(err));
      setPassword("");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell
      icon={isAdmin ? ShieldCheck : LogIn}
      tone={isAdmin ? "navy" : "brand"}
      title={isAdmin ? "Administrator login" : "Log in to TrustPK"}
      subtitle={isAdmin ? "Restricted area. Access is logged." : "Welcome back. Log in to see your dashboard."}
      footer={
        isAdmin ? (
          <Link href="/login" className="font-semibold text-brand-700 hover:underline">Not an administrator? User login</Link>
        ) : (
          <>Don&apos;t have an account? <Link href="/signup" className="font-semibold text-brand-700 hover:underline">Sign up</Link></>
        )
      }
    >
      <form onSubmit={submit} className="space-y-4" noValidate>
        {notice ? <FormAlert kind="success">{notice}</FormAlert> : null}
        {error ? <FormAlert kind="error">{error}</FormAlert> : null}
        <Input label="Email" name="email" type="email" autoComplete="username" required maxLength={254}
          value={email} onChange={(e) => setEmail(e.target.value)} />
        <PasswordInput label="Password" name="password" autoComplete="current-password" required maxLength={128}
          value={password} onChange={(e) => setPassword(e.target.value)} />
        {!isAdmin ? (
          <div className="text-right text-sm">
            <Link href="/forgot-password" className="font-medium text-brand-700 hover:underline">Forgot password?</Link>
          </div>
        ) : null}
        <Button type="submit" loading={submitting} disabled={!email || !password} className="w-full">
          Log in
        </Button>
      </form>
    </AuthShell>
  );
}
