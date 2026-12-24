from datetime import timedelta
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import Opportunity, Referral, utcnow
from app.schemas import (
    ReferralCreate,
    ReferralDraftRequest,
    ReferralDraftResponse,
    ReferralOut,
    ReferralUpdate,
)
from app.security import ai_rate_limiter, verify_api_token
from app.services.referral_ai import generate_referral_draft

router = APIRouter(
    prefix="/api/v1/referrals",
    tags=["referrals"],
    dependencies=[Depends(verify_api_token)],
)


def _to_referral_out(ref: Referral) -> ReferralOut:
    now = utcnow()
    follow_up = ref.follow_up_at
    if follow_up and follow_up.tzinfo is None:
        from datetime import timezone
        follow_up = follow_up.replace(tzinfo=timezone.utc)
    needs_follow_up = bool(ref.status == "SENT" and follow_up is not None and follow_up <= now)

    return ReferralOut(
        id=ref.id,
        opportunity_id=ref.opportunity_id,
        opportunity_title=ref.opportunity.title if ref.opportunity else None,
        company_name=ref.opportunity.company_name if ref.opportunity else None,
        contact_name=ref.contact_name,
        profile_url=ref.profile_url,
        contact_type=ref.contact_type,
        status=ref.status,
        notes=ref.notes,
        sent_at=ref.sent_at,
        follow_up_at=ref.follow_up_at,
        needs_follow_up=needs_follow_up,
        created_at=ref.created_at,
        updated_at=ref.updated_at,
    )


@router.post("/draft", response_model=ReferralDraftResponse)
async def draft_referral_message(
    request: Request,
    payload: ReferralDraftRequest,
    db: AsyncSession = Depends(get_db),
):
    ai_rate_limiter.check(request)
    opp = await db.get(Opportunity, payload.opportunity_id)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return await generate_referral_draft(opp, payload.target_name, payload.target_type)


@router.get("", response_model=List[ReferralOut])
async def list_referrals(
    pending_followup_only: bool = Query(default=False),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(Referral)
        .options(selectinload(Referral.opportunity))
        .order_by(Referral.updated_at.desc())
    )
    rows = (await db.execute(stmt)).scalars().all()
    out = [_to_referral_out(r) for r in rows]
    if pending_followup_only:
        out = [r for r in out if r.needs_follow_up]
    return out


@router.post("", response_model=ReferralOut)
async def create_referral(payload: ReferralCreate, db: AsyncSession = Depends(get_db)):
    opp = await db.get(Opportunity, payload.opportunity_id)
    if not opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")

    now = utcnow()
    sent_at = now if payload.status == "SENT" else None
    follow_up_at = (now + timedelta(days=3)) if payload.status == "SENT" else None

    ref = Referral(
        opportunity_id=payload.opportunity_id,
        contact_name=payload.contact_name.strip(),
        profile_url=payload.profile_url,
        contact_type=payload.contact_type,
        status=payload.status,
        notes=payload.notes,
        sent_at=sent_at,
        follow_up_at=follow_up_at,
    )
    db.add(ref)
    await db.commit()
    await db.refresh(ref)
    ref.opportunity = opp
    return _to_referral_out(ref)


@router.patch("/{referral_id}", response_model=ReferralOut)
async def update_referral(
    referral_id: str,
    payload: ReferralUpdate,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Referral).options(selectinload(Referral.opportunity)).where(Referral.id == referral_id)
    ref = (await db.execute(stmt)).scalar_one_or_none()
    if not ref:
        raise HTTPException(status_code=404, detail="Referral not found")

    if payload.contact_name is not None:
        ref.contact_name = payload.contact_name.strip()
    if payload.profile_url is not None:
        ref.profile_url = payload.profile_url
    if payload.notes is not None:
        ref.notes = payload.notes
    if payload.status is not None:
        ref.status = payload.status
        if payload.status == "SENT" and ref.sent_at is None:
            now = utcnow()
            ref.sent_at = now
            ref.follow_up_at = now + timedelta(days=3)

    await db.commit()
    await db.refresh(ref)
    return _to_referral_out(ref)


@router.delete("/{referral_id}")
async def delete_referral(referral_id: str, db: AsyncSession = Depends(get_db)):
    ref = await db.get(Referral, referral_id)
    if not ref:
        raise HTTPException(status_code=404, detail="Referral not found")
    await db.delete(ref)
    await db.commit()
    return {"ok": True}
