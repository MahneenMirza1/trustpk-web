/**
 * Type definitions for the TrustPK Government Schemes module.
 */

export type ProgramStatus = "Active" | "Suspended" | "Expired" | "Verification Pending";
export type ApplicationStatus = "Open" | "Closed" | "Rolling" | "Unknown";
export type DeadlineState = "none" | "upcoming" | "closing_soon" | "passed";
export type EligibilityOverall =
  | "Eligible"
  | "Potentially Eligible"
  | "Not Eligible"
  | "Insufficient Information";

export type SchemeListItem = {
  id: number;
  slug: string;
  name: string;
  region: string;
  districts: string[] | null;
  category: string;
  department: string;
  short_description: string;
  official_url: string;
  apply_url: string | null;
  program_status: ProgramStatus;
  application_status: ApplicationStatus;
  opening_date: string | null;
  closing_date: string | null;
  expiry_date: string | null;
  last_verified_at: string | null;
  is_demo: boolean;
  official_link_valid: boolean;
  days_remaining: number | null;
  deadline_state: DeadlineState;
};

export type SchemeDetail = SchemeListItem & {
  description: string | null;
  benefits: string[] | null;
  eligibility_criteria: string[] | null;
  eligibility_rules: Record<string, unknown> | null;
  required_documents: string[] | null;
  application_process: string[] | null;
  helpline: string | null;
  verification_notes: string | null;
  official_link_reason: string;
  updated_at: string;
};

export type SchemesListResponse = {
  items: SchemeListItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
};

export type FilterCount = { value: string; count: number };

export type SchemeFiltersResponse = {
  regions: FilterCount[];
  categories: FilterCount[];
  program_statuses: FilterCount[];
  application_statuses: FilterCount[];
  total_active: number;
  last_verified_at: string | null;
};

export type LocationsResponse = {
  regions: string[];
  locations: Record<string, Record<string, string[]>>;
};

export type SchemeSearchParams = {
  q?: string;
  region?: string;
  district?: string;
  city?: string;
  include_federal?: boolean;
  category?: string;
  program_status?: string;
  application_status?: string;
  show_expired?: boolean;
  ids?: number[];
  sort?: "relevance" | "deadline" | "name" | "recent";
  page?: number;
  page_size?: number;
};

/** Citizen profile. Stored only in the browser; sent only for eligibility calculation. */
export type SchemeProfile = {
  age?: number | null;
  gender?: "male" | "female" | "transgender" | null;
  region?: string | null;
  district?: string | null;
  city?: string | null;
  monthly_income?: number | null;
  profession?: string | null;
  education_level?: string | null;
  employment_status?: string | null;
  marital_status?: "single" | "married" | "widowed" | "divorced" | null;
  is_student?: boolean | null;
  has_disability?: boolean | null;
  is_bisp_beneficiary?: boolean | null;
  is_pregnant_or_has_infant?: boolean | null;
  pmt_score?: number | null;
  land_acres?: number | null;
};

export type CheckItem = {
  criterion: string;
  required: string;
  user_value: string;
  result: "met" | "not_met" | "unknown" | "manual";
  note: string;
};

export type EligibilityResult = {
  scheme_id: number;
  overall: EligibilityOverall;
  matched: number;
  unmatched: number;
  unknown: number;
  manual: number;
  score: number;
  items: CheckItem[];
};

export type RecommendationItem = {
  scheme: SchemeListItem;
  eligibility: EligibilityResult;
  rank_score: number;
};

export type RecommendationResponse = {
  items: RecommendationItem[];
  evaluated: number;
  ranking_method: string;
};

// ------------------------------------------------------------------ admin
export type AdminSchemeItem = SchemeListItem & {
  is_active: boolean;
  open_review_items: number;
  last_checked_at: string | null;
  last_http_status: number | null;
};

export type ChangeLog = {
  id: number;
  scheme_id: number;
  scheme_name: string | null;
  actor: string;
  action: string;
  changes: Record<string, [unknown, unknown]> | null;
  note: string | null;
  created_at: string;
};

export type AdminSchemeDetail = SchemeDetail & {
  is_active: boolean;
  last_checked_at: string | null;
  last_http_status: number | null;
  change_logs: ChangeLog[];
};

export type ReviewItem = {
  id: number;
  scheme_id: number | null;
  scheme_name: string | null;
  kind: string;
  severity: "low" | "medium" | "high";
  message: string;
  source_url: string | null;
  details: Record<string, unknown> | null;
  status: "open" | "resolved" | "dismissed";
  resolution_note: string | null;
  created_at: string;
  resolved_at: string | null;
};

export type SyncLog = {
  id: number;
  trigger: string;
  schemes_checked: number;
  schemes_changed: number;
  status_updates: number;
  review_items_created: number;
  failures: number;
  discovered: number;
  status: string;
  error_message: string | null;
  started_at: string;
  completed_at: string | null;
};

export type AdminStats = {
  total: number;
  active: number;
  inactive: number;
  by_program_status: Record<string, number>;
  open_review_items: number;
  high_severity_review_items: number;
  last_sync: SyncLog | null;
};

export type SchemeWritePayload = Partial<
  Pick<
    SchemeDetail,
    | "name"
    | "region"
    | "districts"
    | "category"
    | "department"
    | "short_description"
    | "description"
    | "benefits"
    | "eligibility_criteria"
    | "eligibility_rules"
    | "required_documents"
    | "application_process"
    | "official_url"
    | "apply_url"
    | "helpline"
    | "opening_date"
    | "closing_date"
    | "expiry_date"
    | "program_status"
    | "application_status"
    | "verification_notes"
    | "is_demo"
  >
>;

export const SCHEME_REGIONS = [
  "Federal",
  "Punjab",
  "Sindh",
  "Khyber Pakhtunkhwa",
  "Balochistan",
  "Islamabad Capital Territory",
  "Azad Jammu & Kashmir",
  "Gilgit-Baltistan",
] as const;

export const SCHEME_CATEGORIES = [
  "Social Protection",
  "Education & Scholarships",
  "Health & Nutrition",
  "Housing",
  "Loans & Business",
  "Agriculture & Livestock",
  "Skills & Employment",
  "Disability & Inclusion",
] as const;
