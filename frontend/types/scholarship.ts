/**
 * Type definitions for the TrustPK Scholarships module.
 */

import type { CheckItem, DeadlineState, EligibilityOverall } from "@/types/scheme";

export type ScholarshipProgramStatus = "Active" | "Expired" | "Verification Pending";
export type ScholarshipApplicationStatus = "Open" | "Upcoming" | "Closed" | "Unknown";
export type DegreeLevel = "bachelors" | "masters" | "phd" | "postdoc" | "research" | "short_course";
export type FundingType = "fully_funded" | "partially_funded" | "varies" | "not_verified";

export type ScholarshipListItem = {
  id: number;
  slug: string;
  name: string;
  provider: string;
  provider_type: string;
  country: string;
  university: string | null;
  degree_levels: DegreeLevel[];
  fields: string[] | null;
  program_type: "coursework" | "research" | "both";
  funding_type: FundingType;
  covers_tuition: boolean | null;
  covers_stipend: boolean | null;
  covers_accommodation: boolean | null;
  covers_travel: boolean | null;
  description: string;
  min_cgpa: number | null;
  min_percentage: number | null;
  ielts_min: number | null;
  max_age: number | null;
  province_restriction: string[] | null;
  opening_date: string | null;
  deadline: string | null;
  window_note: string | null;
  official_url: string;
  apply_url: string | null;
  program_status: ScholarshipProgramStatus;
  application_status: ScholarshipApplicationStatus;
  last_verified_at: string | null;
  created_at: string;
  official_link_valid: boolean;
  days_remaining: number | null;
  deadline_state: DeadlineState;
  relevance: number | null;
};

export type ScholarshipDetail = ScholarshipListItem & {
  benefits: string[] | null;
  eligibility_criteria: string[] | null;
  eligibility_rules: Record<string, unknown> | null;
  language_requirements: string | null;
  required_education: string | null;
  nationality_restriction: string | null;
  required_documents: string[] | null;
  application_process: string[] | null;
  program_end_date: string | null;
  source_url: string;
  link_vouched_by: string | null;
  verification_notes: string | null;
  official_link_reason: string;
  updated_at: string;
};

export type ScholarshipsListResponse = {
  items: ScholarshipListItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  search_method: string | null;
};

export type FilterCount = { value: string; count: number };

export type ScholarshipFilterOptions = {
  countries: FilterCount[];
  providers: FilterCount[];
  universities: FilterCount[];
  degree_levels: FilterCount[];
  funding_types: FilterCount[];
  application_statuses: FilterCount[];
  program_statuses: FilterCount[];
};

export type ScholarshipDashboardStats = {
  total_verified: number;
  total_listed: number;
  fully_funded: number;
  open_now: number;
  upcoming_windows: number;
  deadlines_next_30_days: number;
  recently_added: ScholarshipListItem[];
  upcoming_deadlines: ScholarshipListItem[];
  last_verified_at: string | null;
};

export type ScholarshipSearchParams = {
  q?: string;
  country?: string;
  university?: string;
  degree?: string;
  field?: string;
  max_min_cgpa?: number;
  funding?: string;
  provider?: string;
  province?: string;
  application_status?: string;
  program_status?: string;
  deadline_before?: string;
  ielts?: "required" | "not_required";
  program_type?: "coursework" | "research";
  show_expired?: boolean;
  ids?: number[];
  sort?: "relevance" | "funding" | "newest" | "deadline";
  page?: number;
  page_size?: number;
};

/** Academic profile. Stored only in this browser; sent only to compute matches/eligibility. */
export type StudentProfile = {
  nationality?: string | null;
  province?: string | null;
  age?: number | null;
  current_education?: "matric" | "intermediate" | "bachelors_2yr" | "bachelors" | "masters" | "mphil" | "phd" | null;
  education_years?: number | null;
  cgpa?: number | null;
  cgpa_scale?: number | null;
  percentage?: number | null;
  desired_degree?: DegreeLevel | null;
  field_of_study?: string | null;
  research_interests?: string | null;
  has_research_experience?: boolean | null;
  work_experience_years?: number | null;
  ielts?: number | null;
  toefl?: number | null;
  gre_total?: number | null;
  financial_need?: boolean | null;
  monthly_family_income?: number | null;
  achievements?: string | null;
  preferred_countries?: string[];
  career_goals?: string | null;
};

export type ScholarshipEligibility = {
  scholarship_id: number;
  overall: EligibilityOverall;
  matched: number;
  unmatched: number;
  unknown: number;
  manual: number;
  items: CheckItem[];
  disclaimer: string;
};

export type MatchItem = {
  scholarship: ScholarshipListItem;
  eligibility: ScholarshipEligibility;
  relevance: number;
  rank_score: number;
  reasons: string[];
};

export type MatchResponse = {
  items: MatchItem[];
  evaluated: number;
  matching_method: string;
  disclaimer: string;
};

export type TrackingStatus = "Interested" | "Planning" | "Applying" | "Submitted";
export const TRACKING_STATUSES: TrackingStatus[] = ["Interested", "Planning", "Applying", "Submitted"];
export const REMINDER_OPTIONS = [30, 15, 7, 3] as const;

export const LEVEL_LABELS: Record<DegreeLevel, string> = {
  bachelors: "Bachelor's",
  masters: "Master's",
  phd: "PhD",
  postdoc: "Postdoc",
  research: "Research",
  short_course: "Short course",
};

export const FUNDING_LABELS: Record<FundingType, string> = {
  fully_funded: "Fully funded",
  partially_funded: "Partially funded",
  varies: "Funding varies",
  not_verified: "Funding not verified",
};

// ------------------------------------------------------------------ admin
export type AdminScholarshipItem = ScholarshipListItem & {
  is_active: boolean;
  open_review_items: number;
  last_checked_at: string | null;
  last_http_status: number | null;
};

export type ScholarshipChangeLog = {
  id: number;
  scholarship_id: number;
  scholarship_name: string | null;
  actor: string;
  action: string;
  changes: Record<string, [unknown, unknown]> | null;
  note: string | null;
  evidence_url: string | null;
  created_at: string;
};

export type AdminScholarshipDetail = ScholarshipDetail & {
  is_active: boolean;
  last_checked_at: string | null;
  last_http_status: number | null;
  change_logs: ScholarshipChangeLog[];
};

export type ScholarshipReviewItem = {
  id: number;
  scholarship_id: number | null;
  scholarship_name: string | null;
  kind: string;
  severity: "low" | "medium" | "high";
  message: string;
  source_url: string | null;
  details: Record<string, unknown> | null;
  status: string;
  resolution_note: string | null;
  created_at: string;
  resolved_at: string | null;
};

export type ScholarshipCandidate = {
  id: number;
  source: string;
  name: string;
  url: string;
  source_url: string;
  evidence: string | null;
  suggested: Record<string, unknown> | null;
  status: string;
  duplicate_of_id: number | null;
  scholarship_id: number | null;
  note: string | null;
  created_at: string;
};

export type ScholarshipSyncLog = {
  id: number;
  trigger: string;
  checked: number;
  changed: number;
  status_updates: number;
  candidates_found: number;
  review_items_created: number;
  failures: number;
  status: string;
  log: string[] | null;
  error_message: string | null;
  started_at: string;
  completed_at: string | null;
};

export type ScholarshipAdminStats = {
  total: number;
  active: number;
  by_program_status: Record<string, number>;
  by_application_status: Record<string, number>;
  pending_candidates: number;
  open_review_items: number;
  high_severity_review_items: number;
  deadlines_next_30_days: number;
  embedding_model: string;
  last_sync: ScholarshipSyncLog | null;
};

export type DuplicatePair = { a: ScholarshipListItem; b: ScholarshipListItem; similarity: number };

export type ScholarshipWritePayload = Partial<
  Omit<ScholarshipDetail, "id" | "slug" | "official_link_valid" | "days_remaining" | "deadline_state" | "relevance" |
    "official_link_reason" | "updated_at" | "created_at" | "last_verified_at" | "min_cgpa" | "min_percentage" |
    "ielts_min" | "max_age">
>;
