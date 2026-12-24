import json
import logging
import httpx

from app.config import get_settings
from app.models import Opportunity
from app.schemas import ReferralDraftResponse

logger = logging.getLogger(__name__)


def _fallback_draft(opp: Opportunity, target_name: str, target_type: str) -> ReferralDraftResponse:
    settings = get_settings()
    skills_short = ", ".join(opp.matched_skills[:4]) if opp.matched_skills else "Java, Spring Boot, Python, SQL"
    job_ref = opp.direct_apply_url or opp.source_url or "the careers portal"

    if target_type == "ALUMNI":
        opener = f"Hi {target_name}, fellow {settings.user_college_name} MCA student here!"
    elif target_type == "RECRUITER":
        opener = f"Hi {target_name}, I noticed {opp.company_name} is hiring for {opp.title}."
    else:
        opener = f"Hi {target_name}, I've been following {opp.company_name}'s engineering work."

    note = (
        f"{opener} I'm a final-year MCA student skilled in {skills_short}. "
        f"Would love to connect & ask for a referral for {opp.title}."
    )
    if len(note) > 300:
        note = note[:297] + "..."

    cold_dm = (
        f"Hi {target_name},\n"
        f"I'm {settings.user_full_name}, a final-year MCA student ({settings.user_college_name}, {settings.user_graduation_year} batch) "
        f"with hands-on experience in {skills_short}.\n"
        f"I'm applying for {opp.title} at {opp.company_name} ({job_ref}) and would be grateful if you could refer me.\n"
        f"Resume: {settings.user_resume_url}"
    )
    return ReferralDraftResponse(
        connection_note=note,
        cold_email_or_dm=cold_dm,
        connection_note_length=len(note),
    )


async def generate_referral_draft(
    opp: Opportunity,
    target_name: str,
    target_type: str,
) -> ReferralDraftResponse:
    settings = get_settings()
    if not settings.gemini_api_key:
        return _fallback_draft(opp, target_name, target_type)

    skills = ", ".join(opp.matched_skills) if opp.matched_skills else settings.user_skills
    job_ref = opp.direct_apply_url or opp.source_url or f"{opp.title} at {opp.company_name}"

    prompt = f"""Write two concise, personalized LinkedIn/email referral outreach messages.
Candidate Profile:
- Name: {settings.user_full_name}
- Degree: MCA Final Year ({settings.user_graduation_year} batch), {settings.user_college_name}
- Core Skills: {settings.user_skills}
- Resume URL: {settings.user_resume_url}

Target Opportunity:
- Role: {opp.title}
- Company: {opp.company_name}
- Matched Skills: {skills}
- Job Link/Ref: {job_ref}

Recipient:
- Name: {target_name}
- Type: {target_type} (ALUMNI = same college alum, ENGINEER = role peer, RECRUITER = talent acquisition)

Rules:
1. "connection_note" MUST be strictly <= 290 characters (hard limit 300 chars).
2. "cold_email_or_dm" MUST be a crisp 4-line pitch mentioning the exact role, job link, skills, and the Resume URL.
3. Return ONLY valid JSON: {{"connection_note": "...", "cold_email_or_dm": "..."}}"""

    endpoint = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.gemini_model}:generateContent"
    )
    headers = {"x-goog-api-key": settings.gemini_api_key}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.4},
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(endpoint, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
        parsed = json.loads(data["candidates"][0]["content"]["parts"][0]["text"])
        note = str(parsed.get("connection_note", "")).strip()
        if len(note) > 300:
            note = note[:297] + "..."
        dm = str(parsed.get("cold_email_or_dm", "")).strip()
        if not note or not dm:
            return _fallback_draft(opp, target_name, target_type)
        return ReferralDraftResponse(
            connection_note=note,
            cold_email_or_dm=dm,
            connection_note_length=len(note),
        )
    except Exception as exc:
        logger.warning("Gemini referral draft failed, using fallback: %s", exc)
        return _fallback_draft(opp, target_name, target_type)
