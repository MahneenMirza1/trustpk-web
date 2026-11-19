"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/common/Button";
import { Modal } from "@/components/common/Modal";
import type { AdminScholarshipDetail, ScholarshipWritePayload } from "@/types/scholarship";
import { FUNDING_LABELS, LEVEL_LABELS } from "@/types/scholarship";

type Props = {
  isOpen: boolean;
  scholarship: AdminScholarshipDetail | null;
  onClose: () => void;
  onSubmit: (p: ScholarshipWritePayload) => Promise<void>;
};

const input = "w-full rounded-xl border border-surface-border bg-white px-3 py-2 text-sm text-navy focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-200";
const lbl = "text-xs font-semibold uppercase tracking-wider text-ink-muted";
const LISTS = ["benefits", "eligibility_criteria", "required_documents", "application_process", "fields", "province_restriction"] as const;
const TEXT = ["name", "provider", "country", "university", "description", "official_url", "apply_url", "source_url",
  "link_vouched_by", "language_requirements", "required_education", "nationality_restriction", "window_note",
  "opening_date", "deadline", "program_end_date", "verification_notes"] as const;
const TRI = ["covers_tuition", "covers_stipend", "covers_accommodation", "covers_travel"] as const;

export function ScholarshipEditorModal({ isOpen, scholarship: s, onClose, onSubmit }: Props) {
  const [f, setF] = useState<Record<string, string>>({});
  const [levels, setLevels] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    setError(null);
    const base: Record<string, string> = {
      provider_type: s?.provider_type ?? "government", program_type: s?.program_type ?? "both",
      funding_type: s?.funding_type ?? "not_verified", program_status: s?.program_status ?? "Verification Pending",
      application_status: s?.application_status ?? "Unknown",
      eligibility_rules: s?.eligibility_rules ? JSON.stringify(s.eligibility_rules, null, 2) : "",
    };
    TEXT.forEach((k) => (base[k] = (s?.[k] as string | null) ?? (k === "official_url" ? "https://" : "")));
    LISTS.forEach((k) => (base[k] = ((s?.[k] as string[] | null) ?? []).join("\n")));
    TRI.forEach((k) => (base[k] = s?.[k] === true ? "yes" : s?.[k] === false ? "no" : ""));
    setF(base);
    setLevels(s?.degree_levels ?? []);
  }, [isOpen, s]);

  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) =>
    setF((p) => ({ ...p, [k]: e.target.value }));

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    let rules: Record<string, unknown> | null = null;
    if (f.eligibility_rules?.trim()) {
      try {
        rules = JSON.parse(f.eligibility_rules);
      } catch {
        return setError("Eligibility rules must be valid JSON.");
      }
    }
    if (!levels.length) return setError("Select at least one degree level.");
    const payload: Record<string, unknown> = {
      degree_levels: levels, eligibility_rules: rules, provider_type: f.provider_type, program_type: f.program_type,
      funding_type: f.funding_type, program_status: f.program_status, application_status: f.application_status,
    };
    TEXT.forEach((k) => (payload[k] = f[k]?.trim() || null));
    LISTS.forEach((k) => {
      const items = (f[k] ?? "").split("\n").map((x) => x.trim()).filter(Boolean);
      payload[k] = items.length ? items : null;
    });
    TRI.forEach((k) => (payload[k] = f[k] === "yes" ? true : f[k] === "no" ? false : null));
    setSaving(true);
    setError(null);
    try {
      await onSubmit(payload as ScholarshipWritePayload);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Save failed.");
    } finally {
      setSaving(false);
    }
  };

  const txt = (k: string, label: string, type = "text") => (
    <div className="space-y-1">
      <label htmlFor={`se-${k}`} className={lbl}>{label}</label>
      <input id={`se-${k}`} type={type} value={f[k] ?? ""} onChange={set(k)} className={input} />
    </div>
  );
  const area = (k: string, label: string, hint = "", rows = 3) => (
    <div className="space-y-1 sm:col-span-2">
      <label htmlFor={`se-${k}`} className={lbl}>{label} {hint && <span className="normal-case tracking-normal text-ink-subtle">— {hint}</span>}</label>
      <textarea id={`se-${k}`} rows={rows} value={f[k] ?? ""} onChange={set(k)} className={input} />
    </div>
  );
  const sel = (k: string, label: string, opts: [string, string][]) => (
    <div className="space-y-1">
      <label htmlFor={`se-${k}`} className={lbl}>{label}</label>
      <select id={`se-${k}`} value={f[k] ?? ""} onChange={set(k)} className={input}>
        {opts.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
    </div>
  );
  const tri: [string, string][] = [["", "Not verified"], ["yes", "Covered"], ["no", "Not covered"]];

  return (
    <Modal isOpen={isOpen} onClose={onClose} size="xl" title={s ? `Edit: ${s.name}` : "Add scholarship"}
      description="Only enter facts read on the official provider page. Links must be official (or vouched for by an official source)."
      className="max-h-[90vh] overflow-y-auto">
      <form onSubmit={submit} className="space-y-4">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          {txt("name", "Name")}
          {txt("provider", "Provider")}
          {sel("provider_type", "Provider type", [["government", "Government"], ["university", "University"], ["foundation", "Foundation"], ["international_org", "International organisation"]])}
          {txt("country", "Host country")}
          {txt("university", "University (optional)")}
          <div className="space-y-1">
            <span className={lbl}>Degree levels</span>
            <div className="flex flex-wrap gap-1.5">
              {Object.entries(LEVEL_LABELS).map(([v, l]) => (
                <label key={v} className="inline-flex items-center gap-1 text-xs">
                  <input type="checkbox" checked={levels.includes(v)} onChange={(e) => setLevels((ls) => (e.target.checked ? [...ls, v] : ls.filter((x) => x !== v)))} /> {l}
                </label>
              ))}
            </div>
          </div>
          {area("description", "Description", "", 3)}
          {sel("funding_type", "Funding", Object.entries(FUNDING_LABELS) as [string, string][])}
          {sel("program_type", "Programme type", [["both", "Coursework or research"], ["coursework", "Coursework"], ["research", "Research"]])}
          {sel("covers_tuition", "Tuition", tri)}
          {sel("covers_stipend", "Stipend", tri)}
          {sel("covers_accommodation", "Accommodation", tri)}
          {sel("covers_travel", "Travel", tri)}
          {area("benefits", "Benefits", "one per line")}
          {area("fields", "Academic fields", "one per line; 'All fields' if unrestricted", 2)}
          {area("eligibility_criteria", "Eligibility criteria (display)", "one per line")}
          {area("eligibility_rules", "Eligibility rules (JSON)",
            'keys: min_cgpa, alt_min_percentage, min_percentage, min_education_years, max_age, max_age_by_level, ielts_min, toefl_min, gre_min_total, nationalities, provinces, min_work_experience_years, requires_research_experience, requires_financial_need, max_monthly_family_income, fields, excluded_fields, manual', 6)}
          {txt("language_requirements", "Language requirements")}
          {txt("required_education", "Required education")}
          {txt("nationality_restriction", "Nationality restriction")}
          {area("province_restriction", "Province restriction", "one per line; empty = none", 2)}
          {area("required_documents", "Required documents", "one per line")}
          {area("application_process", "Application steps", "one per line")}
          {txt("opening_date", "Opening date", "date")}
          {txt("deadline", "Deadline", "date")}
          {txt("program_end_date", "Programme end date", "date")}
          {txt("window_note", "Window note (e.g. year-less dates)")}
          {sel("program_status", "Programme status", [["Active", "Active"], ["Verification Pending", "Verification Pending"], ["Expired", "Expired / discontinued"]])}
          {sel("application_status", "Application status", [["Open", "Open"], ["Upcoming", "Upcoming"], ["Closed", "Closed"], ["Unknown", "Unknown"]])}
          {txt("official_url", "Official URL", "url")}
          {txt("apply_url", "Application URL", "url")}
          {txt("source_url", "Source (evidence) URL", "url")}
          {txt("link_vouched_by", "Official page vouching for the link", "url")}
          {area("verification_notes", "Verification notes", "what was read, where, when", 2)}
        </div>
        {error && <p className="rounded-xl border border-danger/20 bg-danger-soft p-3 text-sm text-danger">{error}</p>}
        <div className="flex justify-end gap-2 border-t border-surface-border pt-4">
          <Button type="button" variant="ghost" onClick={onClose}>Cancel</Button>
          <Button type="submit" loading={saving}>{s ? "Save changes" : "Create scholarship"}</Button>
        </div>
      </form>
    </Modal>
  );
}
