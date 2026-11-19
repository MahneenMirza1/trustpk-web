"use client";

import { CheckCircle2, CircleHelp, ClipboardCheck, XCircle } from "lucide-react";
import type { CheckItem, EligibilityResult } from "@/types/scheme";
import { EligibilityBadge } from "./SchemeStatusBadges";

const RESULT_STYLE: Record<CheckItem["result"], { Icon: typeof CheckCircle2; cls: string; label: string }> = {
  met: { Icon: CheckCircle2, cls: "text-success", label: "Matched" },
  not_met: { Icon: XCircle, cls: "text-danger", label: "Not matched" },
  unknown: { Icon: CircleHelp, cls: "text-ink-subtle", label: "Missing info" },
  manual: { Icon: ClipboardCheck, cls: "text-brand-600", label: "Confirm with department" },
};

const SUMMARY: Record<EligibilityResult["overall"], string> = {
  Eligible: "You meet every published criterion TrustPK can check. Final approval rests with the department.",
  "Potentially Eligible":
    "Nothing rules you out, but some criteria need more information or confirmation by the department.",
  "Not Eligible": "At least one published criterion is not met. Check the items marked in red.",
  "Insufficient Information":
    "We need more details (or the scheme's criteria are not yet verified) to assess eligibility.",
};

export function EligibilityChecklist({ result, compact = false }: { result: EligibilityResult; compact?: boolean }) {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <EligibilityBadge overall={result.overall} />
        <span className="text-xs text-ink-muted">
          {result.matched} matched · {result.unmatched} not matched · {result.unknown} missing · {result.manual} to confirm
        </span>
      </div>
      {!compact && <p className="text-sm text-ink-muted">{SUMMARY[result.overall]}</p>}
      <ul className="divide-y divide-surface-border/70 rounded-xl border border-surface-border">
        {result.items.map((item, idx) => {
          const { Icon, cls, label } = RESULT_STYLE[item.result];
          return (
            <li key={`${item.criterion}-${idx}`} className="flex gap-3 p-3 text-sm">
              <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${cls}`} aria-label={label} />
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-baseline justify-between gap-x-3">
                  <span className="font-semibold text-navy">{item.criterion}</span>
                  <span className={`text-xs font-medium ${cls}`}>{label}</span>
                </div>
                <p className="text-xs text-ink-muted">
                  Required: <span className="text-ink">{item.required}</span>
                  {item.result !== "manual" && (
                    <>
                      {" "}
                      · You: <span className="text-ink">{item.user_value}</span>
                    </>
                  )}
                </p>
                {item.note && !compact && <p className="mt-0.5 text-xs text-ink-subtle">{item.note}</p>}
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
