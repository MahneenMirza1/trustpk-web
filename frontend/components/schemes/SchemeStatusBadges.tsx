"use client";

import {
  AlertCircle,
  Ban,
  CalendarClock,
  CheckCircle2,
  CircleDashed,
  Clock,
  HelpCircle,
  Hourglass,
  PauseCircle,
  XCircle,
} from "lucide-react";
import type {
  ApplicationStatus,
  DeadlineState,
  EligibilityOverall,
  ProgramStatus,
} from "@/types/scheme";

const pill = "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold";

const PROGRAM_STYLES: Record<ProgramStatus, { cls: string; Icon: typeof CheckCircle2; label: string }> = {
  Active: { cls: "border-success/20 bg-success-soft text-success", Icon: CheckCircle2, label: "Program Active" },
  Suspended: { cls: "border-warning/30 bg-warning-soft text-amber-700", Icon: PauseCircle, label: "Suspended" },
  Expired: { cls: "border-surface-border bg-slate-100 text-ink-muted", Icon: Ban, label: "Program Expired" },
  "Verification Pending": {
    cls: "border-brand-100 bg-brand-50 text-brand-700",
    Icon: CircleDashed,
    label: "Verification Pending",
  },
};

export function ProgramStatusBadge({ status }: { status: ProgramStatus }) {
  const { cls, Icon, label } = PROGRAM_STYLES[status] ?? PROGRAM_STYLES["Verification Pending"];
  return (
    <span className={`${pill} ${cls}`} title="Whether the scheme itself is running">
      <Icon className="h-3.5 w-3.5" />
      {label}
    </span>
  );
}

const APPLICATION_STYLES: Record<ApplicationStatus, { cls: string; label: string }> = {
  Open: { cls: "border-success/20 bg-white text-success", label: "Applications Open" },
  Rolling: { cls: "border-brand-100 bg-white text-brand-700", label: "Ongoing Enrolment" },
  Closed: { cls: "border-surface-border bg-white text-ink-muted", label: "Applications Closed" },
  Unknown: { cls: "border-surface-border bg-white text-ink-subtle", label: "Window Not Published" },
};

export function ApplicationStatusBadge({ status }: { status: ApplicationStatus }) {
  const { cls, label } = APPLICATION_STYLES[status] ?? APPLICATION_STYLES.Unknown;
  return (
    <span className={`${pill} ${cls}`} title="Whether applications are currently accepted">
      {label}
    </span>
  );
}

function formatDate(iso: string) {
  return new Date(`${iso}T00:00:00`).toLocaleDateString("en-PK", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function DeadlineCountdown({
  closingDate,
  daysRemaining,
  state,
  size = "sm",
}: {
  closingDate: string | null;
  daysRemaining: number | null;
  state: DeadlineState;
  size?: "sm" | "md";
}) {
  const sizing = size === "sm" ? "text-xs" : "text-sm";
  if (state === "none" || !closingDate) {
    return (
      <span className={`inline-flex items-center gap-1.5 text-ink-subtle ${sizing}`}>
        <CalendarClock className="h-3.5 w-3.5" />
        No verified deadline published
      </span>
    );
  }
  if (state === "passed") {
    return (
      <span className={`inline-flex items-center gap-1.5 text-ink-muted ${sizing}`}>
        <Clock className="h-3.5 w-3.5" />
        Window closed {formatDate(closingDate)}
      </span>
    );
  }
  const urgent = state === "closing_soon";
  const label =
    daysRemaining === 0 ? "Closes today" : `${daysRemaining} day${daysRemaining === 1 ? "" : "s"} left`;
  return (
    <span
      className={`inline-flex items-center gap-1.5 font-semibold ${sizing} ${
        urgent ? "rounded-full border border-amber-200 bg-amber-50 px-2.5 py-0.5 text-amber-800" : "text-navy"
      }`}
    >
      {urgent ? <AlertCircle className="h-3.5 w-3.5 text-amber-600" /> : <Hourglass className="h-3.5 w-3.5 text-brand-600" />}
      {label} · {formatDate(closingDate)}
    </span>
  );
}

const ELIGIBILITY_STYLES: Record<EligibilityOverall, { cls: string; Icon: typeof CheckCircle2 }> = {
  Eligible: { cls: "border-success/20 bg-success-soft text-success", Icon: CheckCircle2 },
  "Potentially Eligible": { cls: "border-brand-100 bg-brand-50 text-brand-700", Icon: HelpCircle },
  "Not Eligible": { cls: "border-danger/15 bg-danger-soft text-danger", Icon: XCircle },
  "Insufficient Information": { cls: "border-surface-border bg-page text-ink-muted", Icon: CircleDashed },
};

export function EligibilityBadge({ overall }: { overall: EligibilityOverall }) {
  const { cls, Icon } = ELIGIBILITY_STYLES[overall];
  return (
    <span className={`${pill} ${cls}`}>
      <Icon className="h-3.5 w-3.5" />
      {overall}
    </span>
  );
}

export function formatVerifiedDate(iso: string | null) {
  if (!iso) return null;
  return new Date(iso).toLocaleDateString("en-PK", { day: "numeric", month: "short", year: "numeric" });
}
