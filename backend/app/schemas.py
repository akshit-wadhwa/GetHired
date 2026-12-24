from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


def _validate_http_url(v: Optional[str]) -> Optional[str]:
    if v is None or v.strip() == "":
        return None
    u = v.strip()
    if not u.startswith(("http://", "https://")):
        raise ValueError("URL must start with http:// or https://")
    return u


CategoryType = Literal["INTERNSHIP", "JOB", "WALK_IN", "STARTUP"]
FinalYearStatusType = Literal["ELIGIBLE", "UNCLEAR", "NOT_ELIGIBLE"]
LocationType = Literal["REMOTE", "HYBRID", "ONSITE"]
ActionStatusType = Literal["SAVED", "APPLIED", "DISMISSED"]
ContactType = Literal["ALUMNI", "ENGINEER", "RECRUITER"]
ReferralStatusType = Literal["TO_MESSAGE", "SENT", "REPLIED", "REFERRED", "GHOSTED"]


class OpportunityIn(BaseModel):
    title: str = Field(..., min_length=2, max_length=300)
    company_name: str = Field(..., min_length=1, max_length=200)
    category: CategoryType
    mca_eligible: bool = True
    final_year_status: FinalYearStatusType = "UNCLEAR"
    location_type: LocationType = "ONSITE"
    city_state: Optional[str] = None
    walkin_datetime: Optional[str] = None
    walkin_venue: Optional[str] = None
    experience_required: str = "Fresher (0 yrs)"
    stipend_or_salary: Optional[str] = None
    matched_skills: List[str] = Field(default_factory=list)
    direct_apply_url: Optional[str] = None
    source_url: Optional[str] = None
    primary_source: str = "Unknown"
    summary: str = ""
    eligibility_reason: str = ""
    raw_text: Optional[str] = None


class OpportunityOut(BaseModel):
    id: str
    canonical_hash: str
    title: str
    company_name: str
    category: CategoryType
    mca_eligible: bool
    final_year_status: FinalYearStatusType
    location_type: LocationType
    city_state: Optional[str] = None
    walkin_datetime: Optional[str] = None
    walkin_venue: Optional[str] = None
    experience_required: str
    stipend_or_salary: Optional[str] = None
    matched_skills: List[str]
    direct_apply_url: Optional[str] = None
    source_url: Optional[str] = None
    is_official_ats: bool
    primary_source: str
    sources_seen: List[str]
    summary: str
    eligibility_reason: str
    raw_text: Optional[str] = None
    detected_at: datetime
    updated_at: datetime
    user_status: Optional[ActionStatusType] = None
    match_score: int = 0
    is_watchlist: bool = False

    model_config = {"from_attributes": True}


class OpportunityListResponse(BaseModel):
    items: List[OpportunityOut]
    total: int
    counts_by_category: dict


class UserActionIn(BaseModel):
    status: ActionStatusType
    notes: Optional[str] = None


class UserActionOut(BaseModel):
    id: str
    opportunity_id: str
    status: ActionStatusType
    notes: Optional[str] = None
    updated_at: datetime

    model_config = {"from_attributes": True}


class IngestionLogIn(BaseModel):
    source_name: str
    status: Literal["SUCCESS", "PARTIAL", "ERROR"] = "SUCCESS"
    raw_count: int = 0
    stage1_passed: int = 0
    stage2_eligible: int = 0
    merged_count: int = 0
    error_message: Optional[str] = None
    duration_ms: int = 0


class IngestBatchResult(BaseModel):
    created: int
    merged: int
    skipped_not_eligible: int
    opportunities: List[OpportunityOut]


class DeviceTokenIn(BaseModel):
    token: str = Field(..., min_length=10, max_length=512)
    platform: Literal["ANDROID", "WEB"] = "ANDROID"
    device_name: Optional[str] = None


class ReferralDraftRequest(BaseModel):
    opportunity_id: str
    target_name: str = Field(..., min_length=1, max_length=200)
    target_type: ContactType


class ReferralDraftResponse(BaseModel):
    connection_note: str
    cold_email_or_dm: str
    connection_note_length: int


class ReferralCreate(BaseModel):
    opportunity_id: str
    contact_name: str = Field(..., min_length=1, max_length=200)
    profile_url: Optional[str] = None
    contact_type: ContactType
    status: ReferralStatusType = "TO_MESSAGE"
    notes: Optional[str] = None

    @field_validator("profile_url")
    @classmethod
    def check_profile_url(cls, v: Optional[str]) -> Optional[str]:
        return _validate_http_url(v)


class ReferralUpdate(BaseModel):
    status: Optional[ReferralStatusType] = None
    notes: Optional[str] = None
    contact_name: Optional[str] = None
    profile_url: Optional[str] = None

    @field_validator("profile_url")
    @classmethod
    def check_profile_url(cls, v: Optional[str]) -> Optional[str]:
        return _validate_http_url(v)


class ReferralOut(BaseModel):
    id: str
    opportunity_id: str
    opportunity_title: Optional[str] = None
    company_name: Optional[str] = None
    contact_name: str
    profile_url: Optional[str] = None
    contact_type: ContactType
    status: ReferralStatusType
    notes: Optional[str] = None
    sent_at: Optional[datetime] = None
    follow_up_at: Optional[datetime] = None
    needs_follow_up: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
