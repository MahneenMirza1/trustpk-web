"use client";

import { useEffect, useMemo, useState } from "react";
import { Lock, Sparkles } from "lucide-react";
import { Button } from "@/components/common/Button";
import { Modal } from "@/components/common/Modal";
import type { LocationsResponse, SchemeProfile } from "@/types/scheme";
import { SCHEME_REGIONS } from "@/types/scheme";

type Props = {
  isOpen: boolean;
  onClose: () => void;
  profile: SchemeProfile | null;
  locations: LocationsResponse | null;
  onSave: (profile: SchemeProfile) => void;
  onClear: () => void;
};

const inputCls =
  "w-full rounded-xl border border-surface-border bg-white px-3 py-2 text-sm text-navy shadow-sm transition hover:border-brand-300 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-200 disabled:bg-page disabled:text-ink-subtle";
const labelCls = "text-xs font-semibold uppercase tracking-wider text-ink-muted";

const PROFESSIONS = [
  ["", "Prefer not to say"],
  ["student", "Student"],
  ["farmer", "Farmer"],
  ["labourer", "Labourer / Daily wager"],
  ["business_owner", "Small business owner"],
  ["government_employee", "Government employee"],
  ["private_employee", "Private sector employee"],
  ["artist", "Artist"],
  ["writer", "Writer"],
  ["poet", "Poet"],
  ["media_worker", "Media worker"],
  ["homemaker", "Homemaker"],
  ["other", "Other"],
] as const;

const EDUCATION = [
  ["", "Prefer not to say"],
  ["none", "No formal education"],
  ["primary", "Primary"],
  ["middle", "Middle"],
  ["matric", "Matric / SSC"],
  ["intermediate", "Intermediate / HSSC"],
  ["bachelors", "Bachelor's"],
  ["masters", "Master's"],
  ["phd", "PhD"],
] as const;

const EMPLOYMENT = [
  ["", "Prefer not to say"],
  ["unemployed", "Unemployed"],
  ["employed", "Employed"],
  ["self_employed", "Self-employed"],
  ["farmer", "Farming"],
  ["student", "Studying"],
  ["retired", "Retired"],
] as const;

type TriState = "" | "yes" | "no";
const toTri = (v: boolean | null | undefined): TriState => (v === true ? "yes" : v === false ? "no" : "");
const fromTri = (v: TriState) => (v === "yes" ? true : v === "no" ? false : null);
const toNum = (v: string) => (v.trim() === "" || Number.isNaN(Number(v)) ? null : Number(v));

export function EligibilityProfileModal({ isOpen, onClose, profile, locations, onSave, onClear }: Props) {
  const [form, setForm] = useState<Record<string, string>>({});

  useEffect(() => {
    if (!isOpen) return;
    const p = profile ?? {};
    setForm({
      age: p.age?.toString() ?? "",
      gender: p.gender ?? "",
      region: p.region ?? "",
      district: p.district ?? "",
      city: p.city ?? "",
      monthly_income: p.monthly_income?.toString() ?? "",
      profession: p.profession ?? "",
      education_level: p.education_level ?? "",
      employment_status: p.employment_status ?? "",
      marital_status: p.marital_status ?? "",
      pmt_score: p.pmt_score?.toString() ?? "",
      land_acres: p.land_acres?.toString() ?? "",
      is_student: toTri(p.is_student),
      has_disability: toTri(p.has_disability),
      is_bisp_beneficiary: toTri(p.is_bisp_beneficiary),
      is_pregnant_or_has_infant: toTri(p.is_pregnant_or_has_infant),
    });
  }, [isOpen, profile]);

  const set = (key: string, value: string) =>
    setForm((prev) => {
      const next = { ...prev, [key]: value };
      if (key === "region") {
        next.district = "";
        next.city = "";
      }
      if (key === "district") next.city = "";
      return next;
    });

  const regionLocations = form.region && form.region !== "Federal" ? locations?.locations[form.region] : undefined;
  const districts = useMemo(() => Object.keys(regionLocations || {}).sort(), [regionLocations]);
  const cities = (form.district && regionLocations?.[form.district]) || [];

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    onSave({
      age: toNum(form.age),
      gender: (form.gender || null) as SchemeProfile["gender"],
      region: form.region || null,
      district: form.district || null,
      city: form.city || null,
      monthly_income: toNum(form.monthly_income),
      profession: form.profession || null,
      education_level: form.education_level || null,
      employment_status: form.employment_status || null,
      marital_status: (form.marital_status || null) as SchemeProfile["marital_status"],
      pmt_score: toNum(form.pmt_score),
      land_acres: toNum(form.land_acres),
      is_student: fromTri(form.is_student as TriState),
      has_disability: fromTri(form.has_disability as TriState),
      is_bisp_beneficiary: fromTri(form.is_bisp_beneficiary as TriState),
      is_pregnant_or_has_infant: fromTri(form.is_pregnant_or_has_infant as TriState),
    });
    onClose();
  };

  const select = (key: string, options: readonly (readonly [string, string])[]) => (
    <select id={`p-${key}`} value={form[key] ?? ""} onChange={(e) => set(key, e.target.value)} className={inputCls}>
      {options.map(([v, l]) => (
        <option key={v} value={v}>
          {l}
        </option>
      ))}
    </select>
  );

  const triSelect = (key: string, label: string) => (
    <div className="space-y-1">
      <label htmlFor={`p-${key}`} className={labelCls}>
        {label}
      </label>
      {select(key, [
        ["", "Not sure"],
        ["yes", "Yes"],
        ["no", "No"],
      ])}
    </div>
  );

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      size="xl"
      title="Your Eligibility Profile"
      description="Answer what you can — every field is optional. More answers give more precise results."
      className="max-h-[90vh] overflow-y-auto"
    >
      <div className="mb-5 flex items-start gap-2 rounded-xl border border-brand-100 bg-brand-50/60 p-3 text-xs text-brand-800">
        <Lock className="mt-0.5 h-3.5 w-3.5 shrink-0" />
        Your profile is saved only in this browser. It is sent to TrustPK solely to calculate eligibility and is never stored on
        our servers. Do not enter your CNIC or phone number anywhere on this page.
      </div>

      <form onSubmit={submit} className="space-y-5">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="space-y-1">
            <label htmlFor="p-region" className={labelCls}>
              Province / Region
            </label>
            <select id="p-region" value={form.region ?? ""} onChange={(e) => set("region", e.target.value)} className={inputCls}>
              <option value="">Select</option>
              {SCHEME_REGIONS.filter((r) => r !== "Federal").map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1">
            <label htmlFor="p-district" className={labelCls}>
              District
            </label>
            <select
              id="p-district"
              value={form.district ?? ""}
              disabled={!districts.length}
              onChange={(e) => set("district", e.target.value)}
              className={inputCls}
            >
              <option value="">{districts.length ? "Select" : "Select a province first"}</option>
              {districts.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1">
            <label htmlFor="p-city" className={labelCls}>
              City
            </label>
            <select
              id="p-city"
              value={form.city ?? ""}
              disabled={!cities.length}
              onChange={(e) => set("city", e.target.value)}
              className={inputCls}
            >
              <option value="">{cities.length ? "Select" : "Select a district first"}</option>
              {cities.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1">
            <label htmlFor="p-age" className={labelCls}>
              Age
            </label>
            <input id="p-age" type="number" min={0} max={120} value={form.age ?? ""} onChange={(e) => set("age", e.target.value)} className={inputCls} />
          </div>
          <div className="space-y-1">
            <label htmlFor="p-gender" className={labelCls}>
              Gender
            </label>
            {select("gender", [
              ["", "Prefer not to say"],
              ["female", "Female"],
              ["male", "Male"],
              ["transgender", "Transgender"],
            ])}
          </div>
          <div className="space-y-1">
            <label htmlFor="p-marital_status" className={labelCls}>
              Marital status
            </label>
            {select("marital_status", [
              ["", "Prefer not to say"],
              ["single", "Single"],
              ["married", "Married"],
              ["widowed", "Widowed"],
              ["divorced", "Divorced"],
            ])}
          </div>

          <div className="space-y-1">
            <label htmlFor="p-monthly_income" className={labelCls}>
              Monthly household income (Rs.)
            </label>
            <input
              id="p-monthly_income"
              type="number"
              min={0}
              value={form.monthly_income ?? ""}
              onChange={(e) => set("monthly_income", e.target.value)}
              className={inputCls}
            />
          </div>
          <div className="space-y-1">
            <label htmlFor="p-profession" className={labelCls}>
              Profession
            </label>
            {select("profession", PROFESSIONS)}
          </div>
          <div className="space-y-1">
            <label htmlFor="p-employment_status" className={labelCls}>
              Employment
            </label>
            {select("employment_status", EMPLOYMENT)}
          </div>

          <div className="space-y-1">
            <label htmlFor="p-education_level" className={labelCls}>
              Highest education
            </label>
            {select("education_level", EDUCATION)}
          </div>
          <div className="space-y-1">
            <label htmlFor="p-pmt_score" className={labelCls}>
              BISP PMT score (if known)
            </label>
            <input
              id="p-pmt_score"
              type="number"
              min={0}
              max={100}
              step="0.01"
              value={form.pmt_score ?? ""}
              onChange={(e) => set("pmt_score", e.target.value)}
              className={inputCls}
            />
          </div>
          <div className="space-y-1">
            <label htmlFor="p-land_acres" className={labelCls}>
              Agricultural land (acres)
            </label>
            <input
              id="p-land_acres"
              type="number"
              min={0}
              step="0.1"
              value={form.land_acres ?? ""}
              onChange={(e) => set("land_acres", e.target.value)}
              className={inputCls}
            />
          </div>

          {triSelect("is_student", "Currently a student?")}
          {triSelect("has_disability", "Person with disability?")}
          {triSelect("is_bisp_beneficiary", "BISP beneficiary household?")}
          {triSelect("is_pregnant_or_has_infant", "Pregnant / mother of child under 2?")}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-surface-border pt-4">
          {profile ? (
            <button
              type="button"
              onClick={() => {
                onClear();
                onClose();
              }}
              className="text-xs font-medium text-ink-subtle transition hover:text-danger"
            >
              Delete my saved profile
            </button>
          ) : (
            <span />
          )}
          <div className="flex gap-2">
            <Button type="button" variant="ghost" onClick={onClose}>
              Cancel
            </Button>
            <Button type="submit" className="gap-2">
              <Sparkles className="h-4 w-4" />
              Show My Schemes
            </Button>
          </div>
        </div>
      </form>
    </Modal>
  );
}
