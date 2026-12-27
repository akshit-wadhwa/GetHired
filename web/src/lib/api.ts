import type {
  ActionStatus,
  CategoryType,
  ContactType,
  Opportunity,
  OpportunityListResponse,
  Referral,
  ReferralDraftResponse,
  ReferralStatus,
} from "./types";

export const API_BASE = "/api/proxy";

export const WS_BASE =
  process.env.NEXT_PUBLIC_WS_URL?.replace(/\/$/, "") || "ws://localhost:8000";

export const USER_COLLEGE_NAME =
  process.env.NEXT_PUBLIC_USER_COLLEGE_NAME || "NIT Trichy";

export function authHeaders(extra: Record<string, string> = {}): Record<string, string> {
  return extra;
}

export function getWsFeedUrl(): string {
  return `${WS_BASE}/ws/feed`;
}

export async function fetchOpportunities(params: {
  category: CategoryType;
  location_scope: string;
  city?: string;
  final_year_only: boolean;
  stipend_filter?: string;
  skill?: string;
  include_archived?: boolean;
  source?: string;
  search?: string;
  status_filter?: string;
  sort_by?: string;
  limit?: number;
  offset?: number;
}): Promise<OpportunityListResponse> {
  const sp = new URLSearchParams();
  sp.set("category", params.category);
  sp.set("location_scope", params.location_scope);
  if (params.city) sp.set("city", params.city);
  if (params.final_year_only) sp.set("final_year_only", "true");
  if (params.stipend_filter) sp.set("stipend_filter", params.stipend_filter);
  if (params.skill) sp.set("skill", params.skill);
  if (params.include_archived) sp.set("include_archived", "true");
  if (params.source) sp.set("source", params.source);
  if (params.search) sp.set("search", params.search);
  if (params.status_filter) sp.set("status_filter", params.status_filter);
  if (params.sort_by) sp.set("sort_by", params.sort_by);
  sp.set("limit", String(params.limit ?? 24));
  sp.set("offset", String(params.offset ?? 0));

  const res = await fetch(`${API_BASE}/api/v1/opportunities?${sp.toString()}`, {
    cache: "no-store",
    headers: authHeaders(),
  });
  if (!res.ok) throw new Error("Failed to fetch opportunities");
  return res.json();
}

export async function fetchOpportunityDetail(id: string): Promise<Opportunity> {
  const res = await fetch(`${API_BASE}/api/v1/opportunities/${id}`, {
    cache: "no-store",
    headers: authHeaders(),
  });
  if (!res.ok) throw new Error("Failed to fetch opportunity detail");
  return res.json();
}

export async function setOpportunityAction(
  opportunityId: string,
  status: ActionStatus
): Promise<void> {
  const res = await fetch(
    `${API_BASE}/api/v1/opportunities/${opportunityId}/action`,
    {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ status }),
    }
  );
  if (!res.ok) throw new Error("Failed to update status");
}

export async function draftReferral(payload: {
  opportunity_id: string;
  target_name: string;
  target_type: ContactType;
}): Promise<ReferralDraftResponse> {
  const res = await fetch(`${API_BASE}/api/v1/referrals/draft`, {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("Failed to draft referral");
  return res.json();
}

export async function fetchReferrals(
  pendingFollowupOnly = false
): Promise<Referral[]> {
  const res = await fetch(
    `${API_BASE}/api/v1/referrals?pending_followup_only=${pendingFollowupOnly}`,
    { cache: "no-store", headers: authHeaders() }
  );
  if (!res.ok) throw new Error("Failed to fetch referrals");
  return res.json();
}

export async function createReferral(payload: {
  opportunity_id: string;
  contact_name: string;
  profile_url?: string;
  contact_type: ContactType;
  status: ReferralStatus;
  notes?: string;
}): Promise<Referral> {
  const res = await fetch(`${API_BASE}/api/v1/referrals`, {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("Failed to save referral");
  return res.json();
}

export async function updateReferralStatus(
  id: string,
  status: ReferralStatus
): Promise<Referral> {
  const res = await fetch(`${API_BASE}/api/v1/referrals/${id}`, {
    method: "PATCH",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ status }),
  });
  if (!res.ok) throw new Error("Failed to update referral");
  return res.json();
}

export async function uploadPoster(
  file: File,
  cityState?: string,
  notes?: string
): Promise<Opportunity> {
  const fd = new FormData();
  fd.append("file", file);
  if (cityState) fd.append("city_state", cityState);
  if (notes) fd.append("notes", notes);

  const res = await fetch(`${API_BASE}/api/v1/ingest/poster`, {
    method: "POST",
    headers: authHeaders(),
    body: fd,
  });
  if (!res.ok) throw new Error("Poster upload failed");
  return res.json();
}

export function timeAgo(iso: string): string {
  const normalized =
    iso.endsWith("Z") || /[+-]\d{2}:\d{2}$/.test(iso) ? iso : `${iso}Z`;
  const diffSec = Math.max(
    0,
    Math.floor((Date.now() - new Date(normalized).getTime()) / 1000)
  );
  if (diffSec < 60) return "Just now";
  const mins = Math.floor(diffSec / 60);
  if (mins < 60) return `${mins} min ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs} hr ago`;
  const days = Math.floor(hrs / 24);
  return `${days}d ago`;
}
