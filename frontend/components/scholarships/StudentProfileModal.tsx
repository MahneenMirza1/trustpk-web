"use client";

import { useEffect, useState } from "react";
import { Lock, Sparkles } from "lucide-react";
import { Button } from "@/components/common/Button";
import { Modal } from "@/components/common/Modal";
import type { StudentProfile } from "@/types/scholarship";
import { LEVEL_LABELS } from "@/types/scholarship";

type Props = {
  isOpen: boolean;
  onClose: () => void;
  profile: StudentProfile | null;
  onSave: (p: StudentProfile) => void;
  onClear: () => void;
};

const input =
  "w-full rounded-xl border border-surface-border bg-white px-3 py-2 text-sm text-navy shadow-sm transition hover:border-brand-300 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-200";
const lbl = "text-xs font-semibold uppercase tracking-wider text-ink-muted";

const PROVINCES = ["Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan", "Islamabad Capital Territory", "Azad Jammu & Kashmir", "Gilgit-Baltistan"];
const COUNTRIES = ["United States", "United Kingdom", "Germany", "France", "Japan", "South Korea", "China", "Türkiye", "Australia", "Hungary", "Switzerland", "Pakistan"];
const EDUCATION: [string, string][] = [
  ["", "Select"], ["matric", "Matric / O-Level"], ["intermediate", "Intermediate / A-Level"],
  ["bachelors_2yr", "2-year Bachelor's (14 yrs)"], ["bachelors", "4-year Bachelor's (16 yrs)"],
  ["masters", "Master's (16 yrs)"], ["mphil", "MS / M.Phil (18 yrs)"], ["phd", "PhD"],
];

const num = (v: string) => (v.trim() === "" || Number.isNaN(Number(v)) ? null : Number(v));
const tri = (v: boolean | null | undefined) => (v === true ? "yes" : v === false ? "no" : "");
const fromTri = (v: string) => (v === "yes" ? true : v === "no" ? false : null);

export function StudentProfileModal({ isOpen, onClose, profile, onSave, onClear }: Props) {
  const [f, setF] = useState<Record<string, string>>({});
  const [countries, setCountries] = useState<string[]>([]);

  useEffect(() => {
    if (!isOpen) return;
    const p = profile ?? {};
    setF({
      nationality: p.nationality ?? "Pakistan", province: p.province ?? "", age: p.age?.toString() ?? "",
      current_education: p.current_education ?? "", cgpa: p.cgpa?.toString() ?? "", cgpa_scale: (p.cgpa_scale ?? 4).toString(),
      percentage: p.percentage?.toString() ?? "", desired_degree: p.desired_degree ?? "", field_of_study: p.field_of_study ?? "",
      research_interests: p.research_interests ?? "", has_research_experience: tri(p.has_research_experience),
      work_experience_years: p.work_experience_years?.toString() ?? "", ielts: p.ielts?.toString() ?? "",
      toefl: p.toefl?.toString() ?? "", gre_total: p.gre_total?.toString() ?? "", financial_need: tri(p.financial_need),
      monthly_family_income: p.monthly_family_income?.toString() ?? "", achievements: p.achievements ?? "",
      career_goals: p.career_goals ?? "",
    });
    setCountries(p.preferred_countries ?? []);
  }, [isOpen, profile]);

  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) =>
    setF((prev) => ({ ...prev, [k]: e.target.value }));

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    onSave({
      nationality: f.nationality || null, province: f.province || null, age: num(f.age),
      current_education: (f.current_education || null) as StudentProfile["current_education"],
      cgpa: num(f.cgpa), cgpa_scale: num(f.cgpa_scale) ?? 4, percentage: num(f.percentage),
      desired_degree: (f.desired_degree || null) as StudentProfile["desired_degree"],
      field_of_study: f.field_of_study.trim() || null, research_interests: f.research_interests.trim() || null,
      has_research_experience: fromTri(f.has_research_experience), work_experience_years: num(f.work_experience_years),
      ielts: num(f.ielts), toefl: num(f.toefl), gre_total: num(f.gre_total), financial_need: fromTri(f.financial_need),
      monthly_family_income: num(f.monthly_family_income), achievements: f.achievements.trim() || null,
      career_goals: f.career_goals.trim() || null, preferred_countries: countries,
    });
    onClose();
  };

  const field = (k: string, label: string, props: React.InputHTMLAttributes<HTMLInputElement> = {}) => (
    <div className="space-y-1">
      <label htmlFor={`sp-${k}`} className={lbl}>{label}</label>
      <input id={`sp-${k}`} value={f[k] ?? ""} onChange={set(k)} className={input} {...props} />
    </div>
  );
  const choice = (k: string, label: string, opts: [string, string][]) => (
    <div className="space-y-1">
      <label htmlFor={`sp-${k}`} className={lbl}>{label}</label>
      <select id={`sp-${k}`} value={f[k] ?? ""} onChange={set(k)} className={input}>
        {opts.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
    </div>
  );
  const yesNo: [string, string][] = [["", "Not sure"], ["yes", "Yes"], ["no", "No"]];

  return (
    <Modal isOpen={isOpen} onClose={onClose} size="xl" title="Your Academic Profile"
      description="All fields are optional. The more you add, the more precise your matches and eligibility checks."
      className="max-h-[90vh] overflow-y-auto">
      <div className="mb-5 flex items-start gap-2 rounded-xl border border-brand-100 bg-brand-50/60 p-3 text-xs text-brand-800">
        <Lock className="mt-0.5 h-3.5 w-3.5 shrink-0" />
        Saved only in this browser. It is sent to TrustPK solely to compute matches and is never stored on our servers.
        Never enter your CNIC, passport or contact details.
      </div>
      <form onSubmit={submit} className="space-y-5">
        <fieldset className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <legend className="mb-2 text-sm font-bold text-navy">Study goals</legend>
          {choice("desired_degree", "Degree you want", [["", "Select"], ...Object.entries(LEVEL_LABELS)] as [string, string][])}
          {field("field_of_study", "Field of study", { placeholder: "e.g. Zoology", maxLength: 120 })}
          {field("research_interests", "Research interests", { placeholder: "e.g. genetics of crop disease", maxLength: 500 })}
          <div className="space-y-1 sm:col-span-3">
            <span className={lbl}>Preferred countries</span>
            <div className="flex flex-wrap gap-1.5">
              {COUNTRIES.map((c) => {
                const on = countries.includes(c);
                return (
                  <button key={c} type="button" aria-pressed={on}
                    onClick={() => setCountries((cs) => (on ? cs.filter((x) => x !== c) : [...cs, c]))}
                    className={`rounded-full border px-3 py-1 text-xs font-semibold transition ${on ? "border-brand-400 bg-brand-50 text-brand-700" : "border-surface-border text-ink-muted hover:border-brand-300"}`}>
                    {c}
                  </button>
                );
              })}
            </div>
          </div>
          <div className="space-y-1 sm:col-span-3">
            <label htmlFor="sp-career_goals" className={lbl}>Career goals</label>
            <textarea id="sp-career_goals" rows={2} maxLength={500} value={f.career_goals ?? ""} onChange={set("career_goals")} className={input}
              placeholder="e.g. become a university researcher in plant genetics" />
          </div>
        </fieldset>

        <fieldset className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <legend className="mb-2 text-sm font-bold text-navy">Academic record</legend>
          {choice("current_education", "Highest completed education", EDUCATION)}
          {field("cgpa", "CGPA", { type: "number", step: "0.01", min: 0, max: 5 })}
          {choice("cgpa_scale", "CGPA scale", [["4", "Out of 4.0"], ["5", "Out of 5.0"]])}
          {field("percentage", "Percentage (if no CGPA)", { type: "number", min: 0, max: 100, step: "0.1" })}
          {choice("has_research_experience", "Research experience / publications?", yesNo)}
          {field("work_experience_years", "Work experience (years)", { type: "number", min: 0, step: "0.5" })}
          {field("ielts", "IELTS overall", { type: "number", min: 0, max: 9, step: "0.5" })}
          {field("toefl", "TOEFL iBT", { type: "number", min: 0, max: 120 })}
          {field("gre_total", "GRE total", { type: "number", min: 260, max: 340 })}
          <div className="space-y-1 sm:col-span-3">
            <label htmlFor="sp-achievements" className={lbl}>Academic achievements</label>
            <textarea id="sp-achievements" rows={2} maxLength={500} value={f.achievements ?? ""} onChange={set("achievements")} className={input}
              placeholder="e.g. gold medal, 2 journal papers" />
          </div>
        </fieldset>

        <fieldset className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <legend className="mb-2 text-sm font-bold text-navy">Background</legend>
          {field("nationality", "Nationality", { maxLength: 60 })}
          {choice("province", "Province / domicile", [["", "Select"], ...PROVINCES.map((p) => [p, p] as [string, string])])}
          {field("age", "Age", { type: "number", min: 10, max: 90 })}
          {choice("financial_need", "Need financial support?", yesNo)}
          {field("monthly_family_income", "Monthly family income (Rs.)", { type: "number", min: 0 })}
        </fieldset>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-surface-border pt-4">
          {profile ? (
            <button type="button" onClick={() => { onClear(); onClose(); }} className="text-xs font-medium text-ink-subtle hover:text-danger">
              Delete my saved profile
            </button>
          ) : <span />}
          <div className="flex gap-2">
            <Button type="button" variant="ghost" onClick={onClose}>Cancel</Button>
            <Button type="submit" className="gap-2"><Sparkles className="h-4 w-4" /> Show My Matches</Button>
          </div>
        </div>
      </form>
    </Modal>
  );
}
