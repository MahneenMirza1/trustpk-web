"use client";

import { Ban, CalendarClock, CheckCircle2, CircleDashed, Clock, Coins, DoorOpen } from "lucide-react";
import type {
  DegreeLevel,
  FundingType,
  ScholarshipApplicationStatus,
  ScholarshipProgramStatus,
} from "@/types/scholarship";
import { FUNDING_LABELS, LEVEL_LABELS } from "@/types/scholarship";

const pill = "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold";

const PROGRAM: Record<ScholarshipProgramStatus, { cls: string; Icon: typeof CheckCircle2; label: string }> = {
  Active: { cls: "border-success/20 bg-success-soft text-success", Icon: CheckCircle2, label: "Programme Active" },
  Expired: { cls: "border-surface-border bg-slate-100 text-ink-muted", Icon: Ban, label: "Programme Discontinued" },
  "Verification Pending": { cls: "border-brand-100 bg-brand-50 text-brand-700", Icon: CircleDashed, label: "Verification Pending" },
};

export function ScholarshipProgramBadge({ status }: { status: ScholarshipProgramStatus }) {
  const { cls, Icon, label } = PROGRAM[status] ?? PROGRAM["Verification Pending"];
  return (
    <span className={`${pill} ${cls}`} title="Does the scholarship programme itself still exist?">
      <Icon className="h-3.5 w-3.5" />
      {label}
    </span>
  );
}

const APPLICATION: Record<ScholarshipApplicationStatus, { cls: string; Icon: typeof DoorOpen; label: string }> = {
  Open: { cls: "border-success/20 bg-white text-success", Icon: DoorOpen, label: "Applications Open" },
  Upcoming: { cls: "border-brand-100 bg-white text-brand-700", Icon: CalendarClock, label: "Opening Soon" },
  Closed: { cls: "border-surface-border bg-white text-ink-muted", Icon: Clock, label: "Current Round Closed" },
  Unknown: { cls: "border-surface-border bg-white text-ink-subtle", Icon: CircleDashed, label: "Dates Not Published" },
};

export function ScholarshipApplicationBadge({ status }: { status: ScholarshipApplicationStatus }) {
  const { cls, Icon, label } = APPLICATION[status] ?? APPLICATION.Unknown;
  return (
    <span className={`${pill} ${cls}`} title="Is the current application window open?">
      <Icon className="h-3.5 w-3.5" />
      {label}
    </span>
  );
}

export function FundingBadge({ funding }: { funding: FundingType }) {
  const cls =
    funding === "fully_funded"
      ? "border-success/20 bg-success-soft text-success"
      : funding === "partially_funded"
      ? "border-warning/30 bg-warning-soft text-amber-700"
      : "border-surface-border bg-page text-ink-muted";
  return (
    <span className={`${pill} ${cls}`}>
      <Coins className="h-3.5 w-3.5" />
      {FUNDING_LABELS[funding]}
    </span>
  );
}

export function LevelChips({ levels }: { levels: DegreeLevel[] }) {
  return (
    <div className="flex flex-wrap gap-1">
      {levels.map((l) => (
        <span key={l} className="rounded-md bg-navy-50 px-1.5 py-0.5 text-[11px] font-bold text-navy">
          {LEVEL_LABELS[l] ?? l}
        </span>
      ))}
    </div>
  );
}
