import { type ReactNode } from "react";
import { AlertCircle, CheckCircle2, type LucideIcon } from "lucide-react";

/** Centered card used by every login / signup / recovery screen. */
export function AuthShell({
  icon: Icon,
  title,
  subtitle,
  children,
  footer,
  tone = "brand",
}: {
  icon: LucideIcon;
  title: string;
  subtitle?: ReactNode;
  children: ReactNode;
  footer?: ReactNode;
  tone?: "brand" | "navy";
}) {
  return (
    <main className="min-h-[calc(100vh-4.25rem)] bg-page px-4 py-10 sm:py-16">
      <div className="mx-auto w-full max-w-md rounded-3xl border border-surface-border bg-white p-6 shadow-card sm:p-8">
        <div
          className={`flex h-12 w-12 items-center justify-center rounded-2xl ${
            tone === "navy" ? "bg-navy text-white" : "bg-brand-100 text-brand-700"
          }`}
        >
          <Icon className="h-6 w-6" aria-hidden />
        </div>
        <h1 className="mt-4 text-2xl font-bold text-navy">{title}</h1>
        {subtitle ? <p className="mt-1 text-sm text-ink-muted">{subtitle}</p> : null}
        <div className="mt-6">{children}</div>
        {footer ? <div className="mt-6 border-t border-surface-border pt-4 text-center text-sm text-ink-muted">{footer}</div> : null}
      </div>
    </main>
  );
}

export function FormAlert({ kind, children }: { kind: "error" | "success"; children: ReactNode }) {
  const Icon = kind === "error" ? AlertCircle : CheckCircle2;
  return (
    <div
      role={kind === "error" ? "alert" : "status"}
      className={`flex items-start gap-2 rounded-xl border px-3 py-2.5 text-sm ${
        kind === "error" ? "border-danger/30 bg-danger-soft text-danger" : "border-success/30 bg-success-soft text-success"
      }`}
    >
      <Icon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
      <span>{children}</span>
    </div>
  );
}

export function errorMessage(err: unknown, fallback = "Something went wrong. Please try again."): string {
  return err instanceof Error && err.message ? err.message : fallback;
}
