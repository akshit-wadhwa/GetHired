import base64
import json
import logging
from typing import Optional

import httpx

from app.config import get_settings
from app.schemas import OpportunityIn

logger = logging.getLogger(__name__)

POSTER_PROMPT = """You are an expert OCR & job-eligibility extractor for an MCA final-year student in India.
Extract details from this job poster / college notice / WhatsApp forward image.
Return ONLY valid JSON matching this exact schema:
{
  "title": "Job or Walk-in Role Title",
  "company_name": "Company Name",
  "category": "WALK_IN",
  "mca_eligible": true,
  "final_year_status": "ELIGIBLE | UNCLEAR | NOT_ELIGIBLE",
  "location_type": "ONSITE | HYBRID | REMOTE",
  "city_state": "City, State or null",
  "walkin_datetime": "Date and time string or null",
  "walkin_venue": "Full venue address or null",
  "experience_required": "0-1 years / Fresher",
  "matched_skills": ["Java", "Spring Boot", "Python", "SQL"],
  "direct_apply_url": "URL or email/contact link if present, else null",
  "summary": "2-sentence crisp summary",
  "eligibility_reason": "Short proof from poster text"
}"""


async def extract_opportunity_from_poster(
    image_bytes: bytes,
    mime_type: str = "image/jpeg",
    city_hint: Optional[str] = None,
    notes: Optional[str] = None,
) -> OpportunityIn:
    settings = get_settings()
    if not settings.gemini_api_key:
        return OpportunityIn(
            title=f"Walk-In Drive ({notes or 'Poster Upload'})",
            company_name="Pending Manual Review",
            category="WALK_IN",
            mca_eligible=True,
            final_year_status="UNCLEAR",
            location_type="ONSITE",
            city_state=city_hint,
            experience_required="Fresher / 0-1 years",
            matched_skills=[],
            primary_source="Poster OCR",
            summary="Poster uploaded without GEMINI_API_KEY configured. Edit or review details manually.",
            eligibility_reason="Uploaded via Poster OCR endpoint.",
        )

    b64_img = base64.b64encode(image_bytes).decode("utf-8")
    hint_text = ""
    if city_hint:
        hint_text += f"\nCity hint from user: {city_hint}"
    if notes:
        hint_text += f"\nUser notes: {notes}"

    endpoint = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.gemini_model}:generateContent"
    )
    headers = {"x-goog-api-key": settings.gemini_api_key}
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": POSTER_PROMPT + hint_text},
                    {"inline_data": {"mime_type": mime_type, "data": b64_img}},
                ]
            }
        ],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.1,
        },
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(endpoint, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()

    raw_json = data["candidates"][0]["content"]["parts"][0]["text"]
    parsed = json.loads(raw_json)

    return OpportunityIn(
        title=parsed.get("title") or "Walk-In Drive",
        company_name=parsed.get("company_name") or "Unknown Company",
        category=parsed.get("category") if parsed.get("category") in ("INTERNSHIP", "JOB", "WALK_IN") else "WALK_IN",
        mca_eligible=bool(parsed.get("mca_eligible", True)),
        final_year_status=parsed.get("final_year_status", "UNCLEAR"),
        location_type=parsed.get("location_type", "ONSITE"),
        city_state=parsed.get("city_state") or city_hint,
        walkin_datetime=parsed.get("walkin_datetime"),
        walkin_venue=parsed.get("walkin_venue"),
        experience_required=parsed.get("experience_required") or "0-1 years",
        matched_skills=parsed.get("matched_skills") or [],
        direct_apply_url=parsed.get("direct_apply_url"),
        primary_source="Poster OCR",
        summary=parsed.get("summary") or "Extracted from uploaded walk-in poster.",
        eligibility_reason=parsed.get("eligibility_reason") or "Extracted via Gemini Vision OCR.",
    )
