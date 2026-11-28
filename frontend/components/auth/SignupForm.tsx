"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { UserPlus } from "lucide-react";
import { Button } from "@/components/common/Button";
import { Input } from "@/components/common/Input";
import { PasswordInput } from "@/components/common/PasswordInput";
import { authApi, passwordProblem } from "@/services/authApi";
import { AuthShell, FormAlert, errorMessage } from "./AuthShell";

/** Public registration. Always creates a "user" account; there is no way to choose a role. */
export function SignupForm() {
  const router = useRouter();
  const [form, setForm] = useState({ name: "", email: "", password: "", confirm: "" });
  const [touched, setTouched] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const set = (key: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm((f) => ({ ...f, [key]: e.target.value }));

  const nameError = form.name.trim().length < 2 ? "Enter your full name." : undefined;
  const emailError = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim()) ? undefined : "Enter a valid email address.";
  const passwordError = passwordProblem(form.password) ?? undefined;
  const confirmError = form.confirm && form.confirm !== form.password ? "Passwords do not match." : undefined;
  const invalid = Boolean(nameError || emailError || passwordError || confirmError || !form.confirm);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setTouched(true);
    if (invalid) return;
    setError(null);
    setSubmitting(true);
    try {
      await authApi.signup(form.name.trim(), form.email.trim(), form.password);
      router.push(`/verify-email?email=${encodeURIComponent(form.email.trim().toLowerCase())}&sent=1`);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell
      icon={UserPlus}
      title="Create your account"
      subtitle="We'll email you a 6-digit code to verify your address."
      footer={<>Already have an account? <Link href="/login" className="font-semibold text-brand-700 hover:underline">Log in</Link></>}
    >
      <form onSubmit={submit} className="space-y-4" noValidate>
        {error ? <FormAlert kind="error">{error}</FormAlert> : null}
        <Input label="Full name" name="name" autoComplete="name" required maxLength={100}
          value={form.name} onChange={set("name")} error={touched ? nameError : undefined} />
        <Input label="Email" name="email" type="email" autoComplete="email" required maxLength={254}
          value={form.email} onChange={set("email")} error={touched ? emailError : undefined} />
        <PasswordInput label="Password" name="password" autoComplete="new-password" required maxLength={128}
          value={form.password} onChange={set("password")} hint="At least 8 characters, with a letter and a number."
          error={touched || form.password ? passwordError : undefined} />
        <PasswordInput label="Confirm password" name="confirm" autoComplete="new-password" required maxLength={128}
          value={form.confirm} onChange={set("confirm")}
          error={touched && !form.confirm ? "Repeat your password." : confirmError} />
        <Button type="submit" loading={submitting} className="w-full">Create account</Button>
      </form>
    </AuthShell>
  );
}
