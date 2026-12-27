import io
from datetime import timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import IngestionLog
from app.schemas import (
    IngestBatchResult,
    IngestionLogIn,
    OpportunityIn,
    OpportunityOut,
)
from app.security import ai_rate_limiter, verify_api_token, verify_ingest_key
from app.services.deduper import upsert_opportunity
from app.services.fcm import send_opportunity_push
from app.services.poster_ocr import extract_opportunity_from_poster
from app.services.telegram_notify import send_telegram_fallback
from app.services.websocket_manager import ws_manager

router = APIRouter(prefix="/api/v1/ingest", tags=["ingest"])

ALLOWED_IMAGE_FORMATS = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


async def _notify_new_opportunity(db: AsyncSession, opp_out: OpportunityOut, opp_model, is_new: bool) -> None:
    event_name = "NEW_OPPORTUNITY" if is_new else "UPDATED_OPPORTUNITY"
    await ws_manager.broadcast(
        {
            "event": event_name,
            "data": opp_out.model_dump(mode="json"),
        }
    )
    if is_new and opp_model.mca_eligible:
        # Golden Window filter: push only for final-year eligible with 2+ skills OR watchlist companies
        from app.config import get_settings
        settings = get_settings()
        is_watchlist = any(p in (opp_model.company_name or "").lower() for p in settings.priority_company_set)
        is_golden = (opp_model.final_year_status == "ELIGIBLE" and len(opp_model.matched_skills or []) >= 2) or is_watchlist
        if is_golden:
            await send_opportunity_push(db, opp_model)
            await send_telegram_fallback(opp_model)


@router.post("/opportunities", response_model=IngestBatchResult, dependencies=[Depends(verify_ingest_key)])
async def ingest_opportunities(
    items: List[OpportunityIn],
    db: AsyncSession = Depends(get_db),
):
    created = 0
    merged = 0
    skipped = 0
    results: List[OpportunityOut] = []

    for item in items:
        if not item.mca_eligible:
            skipped += 1
            continue
        opp, is_new = await upsert_opportunity(db, item)
        if is_new:
            created += 1
        else:
            merged += 1
        await db.commit()
        await db.refresh(opp)

        opp_out = OpportunityOut(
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
            detected_at=opp.detected_at.replace(tzinfo=timezone.utc) if opp.detected_at.tzinfo is None else opp.detected_at,
            updated_at=opp.updated_at.replace(tzinfo=timezone.utc) if opp.updated_at.tzinfo is None else opp.updated_at,
            user_status=None,
        )
        results.append(opp_out)
        await _notify_new_opportunity(db, opp_out, opp, is_new)

    return IngestBatchResult(
        created=created,
        merged=merged,
        skipped_not_eligible=skipped,
        opportunities=results,
    )


@router.post("/logs", dependencies=[Depends(verify_ingest_key)])
async def create_ingestion_log(payload: IngestionLogIn, db: AsyncSession = Depends(get_db)):
    log = IngestionLog(**payload.model_dump())
    db.add(log)
    await db.commit()
    return {"ok": True, "id": log.id}


@router.post("/purge-noise", dependencies=[Depends(verify_ingest_key)])
async def purge_noise(db: AsyncSession = Depends(get_db)):
    from sqlalchemy import delete, or_
    from app.models import Opportunity

    noise_terms = [
        "%connexion%", "%saris%", "%edocket%", "%mca.net%", "%mca chicago%",
        "%maranatha%", "%india news%", "%ppo advantage%", "%welcome to tcs%",
        "%conductor%", "%international trade%", "%abap%", "%java software | oracle%",
        "%java | oracle%", "%ui/ux%",
    ]
    title_filters = [Opportunity.title.ilike(t) for t in noise_terms]
    src_filters = [
        Opportunity.primary_source.in_(["Bing Search", "OffCampusJobs4u", "FreshersNow"]),
    ]
    stmt = delete(Opportunity).where(or_(*title_filters, *src_filters))
    res = await db.execute(stmt)
    await db.commit()
    return {"deleted": res.rowcount}


@router.post("/poster", response_model=OpportunityOut, dependencies=[Depends(verify_api_token)])
async def ingest_poster(
    request: Request,
    file: UploadFile = File(...),
    city_state: Optional[str] = Form(default=None),
    notes: Optional[str] = Form(default=None),
    db: AsyncSession = Depends(get_db),
):
    ai_rate_limiter.check(request)
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file uploaded")
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image exceeds 10MB limit")

    try:
        with Image.open(io.BytesIO(content)) as img:
            img.verify()
            fmt = (img.format or "").upper()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid or corrupted image file")

    if fmt not in ALLOWED_IMAGE_FORMATS:
        raise HTTPException(status_code=415, detail="Unsupported image format (JPEG/PNG/WEBP only)")

    mime_type = ALLOWED_IMAGE_FORMATS[fmt]
    opp_in = await extract_opportunity_from_poster(
        image_bytes=content,
        mime_type=mime_type,
        city_hint=city_state,
        notes=notes,
    )
    opp, is_new = await upsert_opportunity(db, opp_in)
    await db.commit()
    await db.refresh(opp)

    opp_out = OpportunityOut(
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
        detected_at=opp.detected_at.replace(tzinfo=timezone.utc) if opp.detected_at.tzinfo is None else opp.detected_at,
        updated_at=opp.updated_at.replace(tzinfo=timezone.utc) if opp.updated_at.tzinfo is None else opp.updated_at,
        user_status=None,
    )
    await _notify_new_opportunity(db, opp_out, opp, is_new)
    return opp_out
