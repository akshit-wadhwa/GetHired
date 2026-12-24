export type CategoryType = "INTERNSHIP" | "JOB" | "WALK_IN" | "STARTUP";
export type FinalYearStatus = "ELIGIBLE" | "UNCLEAR" | "NOT_ELIGIBLE";
export type LocationType = "REMOTE" | "HYBRID" | "ONSITE";
export type ActionStatus = "SAVED" | "APPLIED" | "DISMISSED";
export type ContactType = "ALUMNI" | "ENGINEER" | "RECRUITER";
export type ReferralStatus = "TO_MESSAGE" | "SENT" | "REPLIED" | "REFERRED" | "GHOSTED";

export interface Opportunity {
  id: string;
  canonical_hash: string;
  title: string;
  company_name: string;
  category: CategoryType;
  mca_eligible: boolean;
  final_year_status: FinalYearStatus;
  location_type: LocationType;
  city_state: string | null;
  walkin_datetime: string | null;
  walkin_venue: string | null;
  experience_required: string;
  stipend_or_salary: string | null;
  matched_skills: string[];
  direct_apply_url: string | null;
  source_url: string | null;
  is_official_ats: boolean;
  primary_source: string;
  sources_seen: string[];
  summary: string;
  eligibility_reason: string;
  raw_text?: string | null;
  detected_at: string;
  updated_at: string;
  user_status: ActionStatus | null;
  match_score?: number;
  is_watchlist?: boolean;
}

export interface GroupedOpportunity extends Opportunity {
  groupedCities: string[];
  groupedIds: string[];
}

export interface OpportunityListResponse {
  items: Opportunity[];
  total: number;
  counts_by_category: Record<CategoryType, number>;
}

export interface ReferralDraftResponse {
  connection_note: string;
  cold_email_or_dm: string;
  connection_note_length: number;
}

export interface Referral {
  id: string;
  opportunity_id: string;
  opportunity_title: string | null;
  company_name: string | null;
  contact_name: string;
  profile_url: string | null;
  contact_type: ContactType;
  status: ReferralStatus;
  notes: string | null;
  sent_at: string | null;
  follow_up_at: string | null;
  needs_follow_up: boolean;
  created_at: string;
  updated_at: string;
}
