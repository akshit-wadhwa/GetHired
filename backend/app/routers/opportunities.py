from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.database import get_db
from app.models import Opportunity, UserAction
from app.schemas import (
    CategoryType,
    OpportunityListResponse,
    OpportunityOut,
    UserActionIn,
    UserActionOut,
)
from app.security import verify_api_token

router = APIRouter(
    prefix="/api/v1/opportunities",
    tags=["opportunities"],
    dependencies=[Depends(verify_api_token)],
)


def _ensure_utc(dt):
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _compute_match(opp: Opportunity) -> tuple[int, bool]:
    settings = get_settings()
    core = {s.lower() for s in settings.user_skill_list}
    matched = {s.lower() for s in (opp.matched_skills or [])}
    overlap = len(core & matched)
    score = min(45, overlap * 12)
    if opp.final_year_status == "ELIGIBLE":
        score += 25
    elif opp.final_year_status == "UNCLEAR":
        score += 10
    if opp.is_official_ats:
        score += 15
    if opp.stipend_min_inr and opp.stipend_min_inr > 0:
        score += 10
    co_low = (opp.company_name or "").lower()
    is_watch = any(p in co_low for p in settings.priority_company_set)
    if is_watch:
        score += 5
    return min(100, score), is_watch


def _to_out(opp: Opportunity) -> OpportunityOut:
    score, is_watch = _compute_match(opp)
    return OpportunityOut(
        id=opp.id,
        canonical_hash=opp.canonical_hash,
        title=opp.title,
        company_name=opp.company_name,
        category=opp.category,
        mca_eligible=opp.mca_eligible,
        final_year_status=opp.final_year_status,
        location_type=opp.location_type,
        city_state=opp.city_state,
        walkin_datetime=opp.walkin_datetime,
        walkin_venue=opp.walkin_venue,
        experience_required=opp.experience_required,
        stipend_or_salary=opp.stipend_or_salary or "Not mentioned",
        matched_skills=opp.matched_skills or [],
        direct_apply_url=opp.direct_apply_url,
        source_url=opp.source_url,
        is_official_ats=opp.is_official_ats,
        primary_source=opp.primary_source,
        sources_seen=opp.sources_seen or [opp.primary_source],
        summary=opp.summary,
        eligibility_reason=opp.eligibility_reason,
        raw_text=opp.raw_text,
        detected_at=_ensure_utc(opp.detected_at),
        updated_at=_ensure_utc(opp.updated_at),
        user_status=opp.user_action.status if opp.user_action else None,
        match_score=score,
        is_watchlist=is_watch,
    )


@router.get("", response_model=OpportunityListResponse)
async def list_opportunities(
    category: Optional[CategoryType] = Query(default=None),
    location_scope: str = Query(default="ALL_INDIA"),  # ALL_INDIA | REMOTE_ONLY | CITY
    city: Optional[str] = Query(default=None),
    final_year_only: bool = Query(default=False),
    stipend_filter: Optional[str] = Query(default=None),  # ANY_PAID | 10K_PLUS | 20K_PLUS | 30K_PLUS | 50K_PLUS | NOT_MENTIONED
    skill: Optional[str] = Query(default=None),  # comma-separated e.g. "java,spring"
    include_archived: bool = Query(default=False),
    source: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    status_filter: str = Query(default="ACTIVE"),  # ACTIVE | SAVED | APPLIED | DISMISSED | ALL
    sort_by: str = Query(default="newest"),  # newest | best_match | highest_stipend
    limit: int = Query(default=24, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(Opportunity)
        .options(selectinload(Opportunity.user_action))
        .outerjoin(UserAction, UserAction.opportunity_id == Opportunity.id)
        .where(Opportunity.mca_eligible.is_(True))
    )

    if status_filter == "ACTIVE":
        stmt = stmt.where(or_(UserAction.status.is_(None), UserAction.status != "DISMISSED"))
        if not include_archived:
            cutoff_7d = datetime.now(timezone.utc) - timedelta(days=7)
            stmt = stmt.where(
                or_(
                    Opportunity.detected_at >= cutoff_7d,
                    UserAction.status.in_(("SAVED", "APPLIED")),
                )
            )
    elif status_filter in ("SAVED", "APPLIED", "DISMISSED"):
        stmt = stmt.where(UserAction.status == status_filter)

    if location_scope == "REMOTE_ONLY":
        stmt = stmt.where(Opportunity.location_type == "REMOTE")
    elif location_scope == "CITY" and city:
        stmt = stmt.where(Opportunity.city_state.ilike(f"%{city.strip()}%"))
    elif city:
        stmt = stmt.where(Opportunity.city_state.ilike(f"%{city.strip()}%"))

    if final_year_only:
        stmt = stmt.where(Opportunity.final_year_status == "ELIGIBLE")

    if stipend_filter in ("PAID", "ANY_PAID"):
        stmt = stmt.where(
            Opportunity.stipend_min_inr.is_not(None),
            Opportunity.stipend_min_inr > 0,
        )
    elif stipend_filter == "10K_PLUS":
        stmt = stmt.where(Opportunity.stipend_min_inr >= 10000)
    elif stipend_filter == "20K_PLUS":
        stmt = stmt.where(Opportunity.stipend_min_inr >= 20000)
    elif stipend_filter == "30K_PLUS":
        stmt = stmt.where(Opportunity.stipend_min_inr >= 30000)
    elif stipend_filter == "50K_PLUS":
        stmt = stmt.where(Opportunity.stipend_min_inr >= 50000)
    elif stipend_filter == "NOT_MENTIONED":
        stmt = stmt.where(Opportunity.stipend_min_inr.is_(None))

    if skill:
        terms = [t.strip() for t in skill.split(",") if t.strip()]
        if terms:
            skill_clauses = []
            for t in terms:
                pat = f"%{t}%"
                skill_clauses.extend(
                    [
                        Opportunity.title.ilike(pat),
                        Opportunity.summary.ilike(pat),
                        cast(Opportunity.matched_skills, String).ilike(pat),
                    ]
                )
            stmt = stmt.where(or_(*skill_clauses))

    if source:
        stmt = stmt.where(Opportunity.primary_source.ilike(f"%{source.strip()}%"))

    if search:
        q = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Opportunity.title.ilike(q),
                Opportunity.company_name.ilike(q),
                Opportunity.summary.ilike(q),
                Opportunity.city_state.ilike(q),
            )
        )

    # Compute counts by category before category filter
    count_stmt = select(Opportunity.category, func.count(Opportunity.id)).where(
        Opportunity.mca_eligible.is_(True)
    )
    count_stmt = count_stmt.outerjoin(UserAction, UserAction.opportunity_id == Opportunity.id)
    if status_filter == "ACTIVE":
        count_stmt = count_stmt.where(or_(UserAction.status.is_(None), UserAction.status != "DISMISSED"))
        if not include_archived:
            cutoff_7d = datetime.now(timezone.utc) - timedelta(days=7)
            count_stmt = count_stmt.where(
                or_(
                    Opportunity.detected_at >= cutoff_7d,
                    UserAction.status.in_(("SAVED", "APPLIED")),
                )
            )
    elif status_filter in ("SAVED", "APPLIED", "DISMISSED"):
        count_stmt = count_stmt.where(UserAction.status == status_filter)
    count_stmt = count_stmt.group_by(Opportunity.category)
    count_rows = (await db.execute(count_stmt)).all()
    counts_by_category = {"INTERNSHIP": 0, "JOB": 0, "WALK_IN": 0, "STARTUP": 0}
    for cat, cnt in count_rows:
        counts_by_category[cat] = cnt

    if category:
        stmt = stmt.where(Opportunity.category == category)

    total_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(total_stmt)).scalar() or 0

    if sort_by == "highest_stipend":
        stmt = stmt.order_by(
            Opportunity.stipend_min_inr.desc().nulls_last(),
            Opportunity.detected_at.desc(),
        )
    else:
        stmt = stmt.order_by(Opportunity.detected_at.desc())

    if sort_by == "best_match":
        # Fetch slice and sort by match_score descending
        rows = (await db.execute(stmt.offset(offset).limit(limit))).scalars().all()
        items_out = sorted([_to_out(r) for r in rows], key=lambda x: x.match_score, reverse=True)
    else:
        rows = (await db.execute(stmt.offset(offset).limit(limit))).scalars().all()
        items_out = [_to_out(r) for r in rows]

    return OpportunityListResponse(
        items=items_out,
        total=total,
        counts_by_category=counts_by_category,
    )


@router.get("/{opportunity_id}", response_model=OpportunityOut)
async def get_opportunity(opportunity_id: str, db: AsyncSession = Depends(get_db)):
    stmt = (
        select(Opportunity)
        .options(selectinload(Opportunity.user_action))
        .where(Opportunity.id == opportunity_id)
    )
    opp = (await db.execute(stmt)).scalar_one_or_none()
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return _to_out(opp)


@router.post("/{opportunity_id}/action", response_model=UserActionOut)
async def set_opportunity_action(
    opportunity_id: str,
    payload: UserActionIn,
    db: AsyncSession = Depends(get_db),
):
    opp = await db.get(Opportunity, opportunity_id)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")

    existing = (
        await db.execute(select(UserAction).where(UserAction.opportunity_id == opportunity_id))
    ).scalar_one_or_none()

    if existing:
        existing.status = payload.status
        if payload.notes is not None:
            existing.notes = payload.notes
        action = existing
    else:
        action = UserAction(
            opportunity_id=opportunity_id,
            status=payload.status,
            notes=payload.notes,
        )
        db.add(action)

    await db.commit()
    await db.refresh(action)
    return action


@router.delete("/{opportunity_id}/action")
async def clear_opportunity_action(opportunity_id: str, db: AsyncSession = Depends(get_db)):
    existing = (
        await db.execute(select(UserAction).where(UserAction.opportunity_id == opportunity_id))
    ).scalar_one_or_none()
    if existing:
        await db.delete(existing)
        await db.commit()
    return {"ok": True}
