"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { Button } from "@/components/common/Button";
import { Input } from "@/components/common/Input";
import { safeNextPath } from "@/lib/auth";
import { AuthCard } from "./AuthCard";
import { useAuth } from "./AuthProvider";

export function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { login, user } = useAuth();
  const nextPath = safeNextPath(searchParams.get("next"));
  const justRegistered = searchParams.get("registered") === "1";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (user) router.replace(nextPath);
  }, [user, nextPath, router]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(email.trim(), password);
      router.replace(nextPath);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Email or password is incorrect.");
    } finally {
      setSubmitting(false);
    }
  }

  const signupHref = nextPath === "/" ? "/signup" : `/signup?next=${encodeURIComponent(nextPath)}`;

  return (
    <AuthCard
      title="Log in"
      description="Log in to open universities, jobs, scholarships, schemes, verification, and the AI assistant."
      footer={
        <>
          New to TrustPK?{" "}
          <Link href={signupHref} className="font-semibold text-brand-700 hover:text-brand-800">
            Create an account
          </Link>
        </>
      }
    >
      <form className="space-y-4" onSubmit={onSubmit} noValidate>
        {justRegistered ? (
          <p className="rounded-xl bg-brand-50 px-3 py-2 text-sm text-brand-800" role="status">
            Account created. Log in with the password you just chose.
          </p>
        ) : null}
        {nextPath !== "/" && !justRegistered ? (
          <p className="rounded-xl bg-brand-50 px-3 py-2 text-sm text-brand-800" role="status">
            Log in to continue to this module.
          </p>
        ) : null}
        <Input
          label="Email"
          name="email"
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
        <Input
          label="Password"
          name="password"
          type="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
        {error ? (
          <p className="text-sm text-danger" role="alert">
            {error}
          </p>
        ) : null}
        <Button type="submit" className="w-full" loading={submitting} disabled={submitting}>
          Log in
        </Button>
      </form>
    </AuthCard>
  );
}
