import hashlib
import re
from typing import Optional, Tuple
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Opportunity, Source, utcnow
from app.schemas import OpportunityIn

ATS_DOMAINS = (
    "greenhouse.io",
    "boards.greenhouse.io",
    "jobs.lever.co",
    "lever.co",
    "jobs.ashbyhq.com",
    "ashbyhq.com",
    "jobs.smartrecruiters.com",
    "smartrecruiters.com",
    "myworkdayjobs.com",
    "workday.com",
    "icims.com",
    "bamboohr.com",
    "jobvite.com",
    "apply.workable.com",
)


def _clean_text(value: Optional[str]) -> str:
    if not value:
        return ""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", value.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def compute_canonical_hash(company_name: str, title: str, location_type: str, city_state: Optional[str]) -> str:
    clean_company = _clean_text(company_name)
    clean_title = _clean_text(title)
    city_or_remote = "remote" if location_type == "REMOTE" else _clean_text(city_state or "india")
    payload = f"{clean_company}|{clean_title}|{city_or_remote}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _parse_monthly_inr(stipend: Optional[str]) -> Optional[int]:
    if not stipend:
        return None
    low = stipend.lower().strip()
    if low in ("not mentioned", "none", ""):
        return None
    if "unpaid" in low:
        return 0
    m = re.search(r"(\d[\d,]*(?:\.\d+)?)", low)
    if not m:
        return None
    num = float(m.group(1).replace(",", ""))
    if "lpa" in low or "/yr" in low or "/year" in low or "annum" in low:
        if num < 100:  # e.g. 6 LPA -> 600,000 / 12 = 50,000/mo
            return int((num * 100000) / 12)
        return int(num / 12)
    if "k" in low and num < 1000:
        num *= 1000
    if "usd" in low or "$" in low:
        if "year" in low or "yr" in low or num > 10000:
            return int((num * 84) / 12)
        return int(num * 84)
    return int(num)


def _valid_http_url(url: Optional[str]) -> Optional[str]:
    if not url:
        return None
    u = url.strip()
    if u.lower() in ("nan", "none", "null") or not u.startswith(("http://", "https://")):
        return None
    return u


def is_official_ats_url(url: Optional[str]) -> bool:
    if not url:
        return False
    try:
        host = urlparse(url).netloc.lower()
    except Exception:
        return False
    return any(domain in host for domain in ATS_DOMAINS) or host.startswith("careers.")


async def _touch_source(db: AsyncSession, source_name: str) -> None:
    result = await db.execute(select(Source).where(Source.name == source_name))
    source = result.scalar_one_or_none()
    if source is None:
        source = Source(
            name=source_name,
            collector_type=source_name.lower().replace(" ", "_"),
            is_active=True,
            last_run_at=utcnow(),
            total_ingested=1,
        )
        db.add(source)
    else:
        source.last_run_at = utcnow()
        source.total_ingested += 1


async def upsert_opportunity(db: AsyncSession, data: OpportunityIn) -> Tuple[Opportunity, bool]:
    """
    Insert or merge an opportunity by canonical hash.
    Returns (opportunity, is_new).
    """
    canonical_hash = compute_canonical_hash(
        data.company_name, data.title, data.location_type, data.city_state
    )
    clean_direct = _valid_http_url(data.direct_apply_url)
    clean_source = _valid_http_url(data.source_url)
    incoming_is_ats = is_official_ats_url(clean_direct)

    result = await db.execute(
        select(Opportunity).where(Opportunity.canonical_hash == canonical_hash)
    )
    existing = result.scalar_one_or_none()

    await _touch_source(db, data.primary_source)

    if existing is not None:
        # Merge: keep earliest detected_at, prefer official ATS URL, union sources & skills
        sources = list(existing.sources_seen or [])
        if data.primary_source not in sources:
            sources.append(data.primary_source)
        existing.sources_seen = sources

        merged_skills = list(dict.fromkeys((existing.matched_skills or []) + (data.matched_skills or [])))
        existing.matched_skills = merged_skills

        if incoming_is_ats and not existing.is_official_ats and clean_direct:
            existing.direct_apply_url = clean_direct
            existing.is_official_ats = True
        elif not _valid_http_url(existing.direct_apply_url) and (clean_direct or clean_source):
            existing.direct_apply_url = clean_direct or clean_source
            existing.is_official_ats = incoming_is_ats

        if not _valid_http_url(existing.source_url) and clean_source:
            existing.source_url = clean_source

        if existing.final_year_status == "UNCLEAR" and data.final_year_status == "ELIGIBLE":
            existing.final_year_status = "ELIGIBLE"
            if data.eligibility_reason:
                existing.eligibility_reason = data.eligibility_reason

        if data.walkin_datetime and not existing.walkin_datetime:
            existing.walkin_datetime = data.walkin_datetime
        if data.walkin_venue and not existing.walkin_venue:
            existing.walkin_venue = data.walkin_venue
        if data.stipend_or_salary and data.stipend_or_salary != "Not mentioned":
            if not existing.stipend_or_salary or existing.stipend_or_salary == "Not mentioned":
                existing.stipend_or_salary = data.stipend_or_salary
                existing.stipend_min_inr = _parse_monthly_inr(data.stipend_or_salary)

        existing.updated_at = utcnow()
        await db.flush()
        return existing, False

    opp = Opportunity(
        canonical_hash=canonical_hash,
        title=data.title.strip(),
        company_name=data.company_name.strip(),
        category=data.category,
        mca_eligible=data.mca_eligible,
        final_year_status=data.final_year_status,
        location_type=data.location_type,
        city_state=data.city_state,
        walkin_datetime=data.walkin_datetime,
        walkin_venue=data.walkin_venue,
        experience_required=data.experience_required,
        stipend_or_salary=data.stipend_or_salary or "Not mentioned",
        stipend_min_inr=_parse_monthly_inr(data.stipend_or_salary),
        matched_skills=list(dict.fromkeys(data.matched_skills or [])),
        direct_apply_url=clean_direct or clean_source,
        source_url=clean_source,
        is_official_ats=incoming_is_ats,
        primary_source=data.primary_source,
        sources_seen=[data.primary_source],
        summary=data.summary or f"{data.title} at {data.company_name}",
        eligibility_reason=data.eligibility_reason or "Matched MCA/Fresher eligibility criteria",
        raw_text=data.raw_text,
    )
    db.add(opp)
    await db.flush()
    return opp, True
