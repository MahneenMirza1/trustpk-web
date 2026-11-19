"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/common/Button";
import { Modal } from "@/components/common/Modal";
import type { AdminSchemeDetail, SchemeWritePayload } from "@/types/scheme";
import { SCHEME_CATEGORIES, SCHEME_REGIONS } from "@/types/scheme";

type Props = {
  isOpen: boolean;
  scheme: AdminSchemeDetail | null; // null = create
  onClose: () => void;
  onSubmit: (payload: SchemeWritePayload) => Promise<void>;
};

const inputCls =
  "w-full rounded-xl border border-surface-border bg-white px-3 py-2 text-sm text-navy shadow-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-200";
const labelCls = "text-xs font-semibold uppercase tracking-wider text-ink-muted";

const LIST_FIELDS = ["benefits", "eligibility_criteria", "required_documents", "application_process", "districts"] as const;
type ListField = (typeof LIST_FIELDS)[number];

const toLines = (v: string[] | null | undefined) => (v ?? []).join("\n");
const fromLines = (v: string) => {
  const items = v.split("\n").map((s) => s.trim()).filter(Boolean);
  return items.length ? items : null;
};

export function SchemeEditorModal({ isOpen, scheme, onClose, onSubmit }: Props) {
  const [form, setForm] = useState<Record<string, string | boolean>>({});
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    setError(null);
    setForm({
      name: scheme?.name ?? "",
      region: scheme?.region ?? "Federal",
      category: scheme?.category ?? SCHEME_CATEGORIES[0],
      department: scheme?.department ?? "",
      short_description: scheme?.short_description ?? "",
      description: scheme?.description ?? "",
      official_url: scheme?.official_url ?? "https://",
      apply_url: scheme?.apply_url ?? "",
      helpline: scheme?.helpline ?? "",
      opening_date: scheme?.opening_date ?? "",
      closing_date: scheme?.closing_date ?? "",
      expiry_date: scheme?.expiry_date ?? "",
      program_status: scheme?.program_status ?? "Verification Pending",
      application_status: scheme?.application_status ?? "Unknown",
      verification_notes: scheme?.verification_notes ?? "",
      eligibility_rules: scheme?.eligibility_rules ? JSON.stringify(scheme.eligibility_rules, null, 2) : "",
      is_demo: scheme?.is_demo ?? false,
      ...Object.fromEntries(LIST_FIELDS.map((f) => [f, toLines(scheme?.[f] as string[] | null)])),
    });
  }, [isOpen, scheme]);

  const set = (k: string, v: string | boolean) => setForm((p) => ({ ...p, [k]: v }));
  const str = (k: string) => (form[k] as string) ?? "";

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    let rules: Record<string, unknown> | null = null;
    if (str("eligibility_rules").trim()) {
      try {
        rules = JSON.parse(str("eligibility_rules"));
      } catch {
        setError("Eligibility rules must be valid JSON.");
        return;
      }
    }
    const payload: SchemeWritePayload = {
      name: str("name").trim(),
      region: str("region"),
      category: str("category"),
      department: str("department").trim(),
      short_description: str("short_description").trim(),
      description: str("description").trim() || null,
      official_url: str("official_url").trim(),
      apply_url: str("apply_url").trim() || null,
      helpline: str("helpline").trim() || null,
      opening_date: str("opening_date") || null,
      closing_date: str("closing_date") || null,
      expiry_date: str("expiry_date") || null,
      program_status: str("program_status") as SchemeWritePayload["program_status"],
      application_status: str("application_status") as SchemeWritePayload["application_status"],
      verification_notes: str("verification_notes").trim() || null,
      eligibility_rules: rules,
      is_demo: Boolean(form.is_demo),
      ...(Object.fromEntries(LIST_FIELDS.map((f) => [f, fromLines(str(f))])) as Record<ListField, string[] | null>),
    };
    setSaving(true);
    try {
      await onSubmit(payload);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Save failed.");
    } finally {
      setSaving(false);
    }
  };

  const text = (k: string, label: string, props: React.InputHTMLAttributes<HTMLInputElement> = {}) => (
    <div className="space-y-1">
      <label htmlFor={`e-${k}`} className={labelCls}>
        {label}
      </label>
      <input id={`e-${k}`} value={str(k)} onChange={(e) => set(k, e.target.value)} className={inputCls} {...props} />
    </div>
  );
  const area = (k: string, label: string, hint?: string, rows = 3) => (
    <div className="space-y-1 sm:col-span-2">
      <label htmlFor={`e-${k}`} className={labelCls}>
        {label} {hint && <span className="normal-case tracking-normal text-ink-subtle">— {hint}</span>}
      </label>
      <textarea id={`e-${k}`} rows={rows} value={str(k)} onChange={(e) => set(k, e.target.value)} className={inputCls} />
    </div>
  );
  const select = (k: string, label: string, options: readonly string[]) => (
    <div className="space-y-1">
      <label htmlFor={`e-${k}`} className={labelCls}>
        {label}
      </label>
      <select id={`e-${k}`} value={str(k)} onChange={(e) => set(k, e.target.value)} className={inputCls}>
        {options.map((o) => (
          <option key={o} value={o}>
            {o}
          </option>
        ))}
      </select>
    </div>
  );

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      size="xl"
      title={scheme ? `Edit: ${scheme.name}` : "Add Government Scheme"}
      description="Only enter information you have read on the official government page. Links must be HTTPS government or statutory domains."
      className="max-h-[90vh] overflow-y-auto"
    >
      <form onSubmit={submit} className="space-y-4">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          {text("name", "Scheme name", { required: true, minLength: 3 })}
          {text("department", "Department / body", { required: true })}
          {select("region", "Region", SCHEME_REGIONS)}
          {select("category", "Category", SCHEME_CATEGORIES)}
          {area("short_description", "Short description", "shown on cards", 2)}
          {area("description", "Full description")}
          {text("official_url", "Official URL", { required: true, type: "url" })}
          {text("apply_url", "Application URL", { type: "url" })}
          {text("helpline", "Helpline")}
          {select("program_status", "Program status", ["Active", "Suspended", "Expired", "Verification Pending"])}
          {select("application_status", "Application status", ["Open", "Closed", "Rolling", "Unknown"])}
          {text("opening_date", "Opening date", { type: "date" })}
          {text("closing_date", "Closing date", { type: "date" })}
          {text("expiry_date", "Program expiry date", { type: "date" })}
          {area("benefits", "Benefits", "one per line")}
          {area("eligibility_criteria", "Eligibility criteria", "one per line")}
          {area("required_documents", "Required documents", "one per line")}
          {area("application_process", "Application steps", "one per line")}
          {area("districts", "Limited to districts", "one per line; leave empty for whole region", 2)}
          {area(
            "eligibility_rules",
            "Eligibility rules (JSON)",
            'e.g. {"min_age": 18, "max_age": 40, "genders": ["female"], "max_pmt_score": 32, "manual": ["..."]}',
            5
          )}
          {area("verification_notes", "Verification notes", "source page and date checked", 2)}
          <label className="inline-flex items-center gap-2 text-sm text-ink">
            <input type="checkbox" checked={Boolean(form.is_demo)} onChange={(e) => set("is_demo", e.target.checked)} />
            Mark as demo data (shows a &quot;Demo data&quot; label to users)
          </label>
        </div>

        {error && <p className="rounded-xl border border-danger/20 bg-danger-soft p-3 text-sm text-danger">{error}</p>}

        <div className="flex justify-end gap-2 border-t border-surface-border pt-4">
          <Button type="button" variant="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={saving}>
            {scheme ? "Save changes" : "Create scheme"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
