from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class RawOpportunity(BaseModel):
    title: str
    company_name: str
    description: str = ""
    location: Optional[str] = None
    is_remote: bool = False
    apply_url: Optional[str] = None
    source_url: Optional[str] = None
    primary_source: str
    stipend_or_salary: Optional[str] = None
    category_hint: Optional[Literal["INTERNSHIP", "JOB", "WALK_IN", "STARTUP"]] = None


class ClassifiedOpportunity(BaseModel):
    category: Literal["INTERNSHIP", "JOB", "WALK_IN", "STARTUP"]
    mca_eligible: bool
    final_year_status: Literal["ELIGIBLE", "UNCLEAR", "NOT_ELIGIBLE"]
    location_type: Literal["REMOTE", "HYBRID", "ONSITE"]
    city_state: Optional[str] = None
    walkin_datetime: Optional[str] = None
    walkin_venue: Optional[str] = None
    experience_required: str = "Fresher (0 yrs)"
    stipend_or_salary: str = "Not mentioned"
    matched_skills: List[str] = Field(default_factory=list)
    direct_apply_url: Optional[str] = None
    summary: str
    eligibility_reason: str
