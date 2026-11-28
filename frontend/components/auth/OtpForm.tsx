"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { KeyRound, MailCheck } from "lucide-react";
import { Button } from "@/components/common/Button";
import { Input } from "@/components/common/Input";
import { PasswordInput } from "@/components/common/PasswordInput";
import { useCooldown } from "@/hooks/useCooldown";
import { authApi, passwordProblem } from "@/services/authApi";
import type { OtpPurpose } from "@/types/auth";
import { AuthShell, FormAlert, errorMessage } from "./AuthShell";

const RESEND_SECONDS = 60; // matches OTP_RESEND_COOLDOWN_SECONDS on the backend

function OtpInput({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  return (
    <Input label="6-digit code" name="code" inputMode="numeric" autoComplete="one-time-code" required
      maxLength={6} pattern="\d{6}" value={value} placeholder="000000"
      className="text-center text-lg font-semibold tracking-[0.5em]"
      onChange={(e) => onChange(e.target.value.replace(/\D/g, "").slice(0, 6))} />
  );
}

function ResendButton({ email, purpose, startActive, onSent }: {
  email: string; purpose: OtpPurpose; startActive: boolean; onSent: (msg: string) => void;
}) {
  const cooldown = useCooldown(RESEND_SECONDS, startActive);
  const [sending, setSending] = useState(false);
  const resend = async () => {
    setSending(true);
    try {
      onSent((await authApi.resendCode(email, purpose)).message);
      cooldown.start();
    } catch (err) {
      onSent(errorMessage(err));
    } finally {
      setSending(false);
    }
  };
  return (
    <button type="button" onClick={resend} disabled={!email || cooldown.active || sending}
      className="text-sm font-semibold text-brand-700 hover:underline disabled:cursor-not-allowed disabled:text-ink-subtle disabled:no-underline">
      {cooldown.active ? `Resend code in ${cooldown.remaining}s` : sending ? "Sending..." : "Resend code"}
    </button>
  );
}

function EmailField({ email, setEmail, locked }: { email: string; setEmail: (v: string) => void; locked: boolean }) {
  return locked ? (
    <p className="text-sm text-ink-muted">Code sent to <strong className="text-navy">{email}</strong>{" "}
      (<button type="button" className="font-medium text-brand-700 hover:underline" onClick={() => setEmail("")}>change</button>)
    </p>
  ) : (
    <Input label="Email" name="email" type="email" autoComplete="email" required maxLength={254}
      value={email} onChange={(e) => setEmail(e.target.value)} />
  );
}

function useEmailParam() {
  const params = useSearchParams();
  const [email, setEmail] = useState(params.get("email") ?? "");
  return { params, email, setEmail, locked: Boolean(params.get("email")) && email === params.get("email") };
}

/** Step after signup: enter the emailed code to activate the account. */
export function VerifyEmailForm() {
  const router = useRouter();
  const { params, email, setEmail, locked } = useEmailParam();
  const [code, setCode] = useState("");
  const [info, setInfo] = useState<string | null>(params.get("sent") ? "We sent a 6-digit code to your email. It expires in 10 minutes." : null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const autoResent = useRef(false);

  // Arriving from a login attempt on an unverified account: send a fresh code once.
  useEffect(() => {
    if (params.get("resend") && email && !autoResent.current) {
      autoResent.current = true;
      authApi.resendCode(email).then((r) => setInfo(r.message)).catch(() => undefined);
    }
  }, [params, email]);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await authApi.verifyEmail(email.trim(), code);
      router.replace(`/login?notice=verified&email=${encodeURIComponent(email.trim())}`);
    } catch (err) {
      setError(errorMessage(err));
      setCode("");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell icon={MailCheck} title="Verify your email" subtitle="Enter the code we emailed you to activate your account."
      footer={<Link href="/login" className="font-semibold text-brand-700 hover:underline">Back to login</Link>}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {info ? <FormAlert kind="success">{info}</FormAlert> : null}
        {error ? <FormAlert kind="error">{error}</FormAlert> : null}
        <EmailField email={email} setEmail={setEmail} locked={locked} />
        <OtpInput value={code} onChange={setCode} />
        <Button type="submit" loading={submitting} disabled={!email || code.length !== 6} className="w-full">Verify email</Button>
        <div className="text-center">
          <ResendButton email={email.trim()} purpose="verify_email" startActive={Boolean(params.get("sent") || params.get("resend"))}
            onSent={setInfo} />
        </div>
      </form>
    </AuthShell>
  );
}

/** Step 1 of password recovery: request a reset code. */
export function ForgotPasswordForm() {
  const router = useRouter();
  const { email, setEmail } = useEmailParam();
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await authApi.forgotPassword(email.trim());
      router.push(`/reset-password?email=${encodeURIComponent(email.trim().toLowerCase())}&sent=1`);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell icon={KeyRound} title="Forgot your password?" subtitle="Enter your account email and we'll send you a reset code."
      footer={<Link href="/login" className="font-semibold text-brand-700 hover:underline">Back to login</Link>}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {error ? <FormAlert kind="error">{error}</FormAlert> : null}
        <Input label="Email" name="email" type="email" autoComplete="email" required maxLength={254}
          value={email} onChange={(e) => setEmail(e.target.value)} />
        <Button type="submit" loading={submitting} disabled={!email} className="w-full">Send reset code</Button>
      </form>
    </AuthShell>
  );
}

/** Step 2 of password recovery: code + new password. */
export function ResetPasswordForm() {
  const router = useRouter();
  const { params, email, setEmail, locked } = useEmailParam();
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [info, setInfo] = useState<string | null>(params.get("sent")
    ? "If an account exists for this email, we sent a 6-digit reset code. It expires in 10 minutes." : null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const pwError = password ? passwordProblem(password) ?? undefined : undefined;
  const mismatch = confirm && confirm !== password ? "Passwords do not match." : undefined;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (pwError || mismatch) return;
    setError(null);
    setSubmitting(true);
    try {
      await authApi.resetPassword(email.trim(), code, password);
      router.replace(`/login?notice=reset&email=${encodeURIComponent(email.trim())}`);
    } catch (err) {
      setError(errorMessage(err));
      setCode("");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthShell icon={KeyRound} title="Reset your password" subtitle="Enter the code from your email and choose a new password."
      footer={<Link href="/login" className="font-semibold text-brand-700 hover:underline">Back to login</Link>}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {info ? <FormAlert kind="success">{info}</FormAlert> : null}
        {error ? <FormAlert kind="error">{error}</FormAlert> : null}
        <EmailField email={email} setEmail={setEmail} locked={locked} />
        <OtpInput value={code} onChange={setCode} />
        <PasswordInput label="New password" name="new-password" autoComplete="new-password" required maxLength={128}
          value={password} onChange={(e) => setPassword(e.target.value)} hint="At least 8 characters, with a letter and a number."
          error={pwError} />
        <PasswordInput label="Confirm new password" name="confirm" autoComplete="new-password" required maxLength={128}
          value={confirm} onChange={(e) => setConfirm(e.target.value)} error={mismatch} />
        <Button type="submit" loading={submitting}
          disabled={!email || code.length !== 6 || !password || Boolean(pwError) || confirm !== password} className="w-full">
          Reset password
        </Button>
        <div className="text-center">
          <ResendButton email={email.trim()} purpose="reset_password" startActive={Boolean(params.get("sent"))} onSent={setInfo} />
        </div>
      </form>
    </AuthShell>
  );
}
