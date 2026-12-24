import asyncio
import hashlib
import json
import logging
import re
import time
from typing import Dict, List, Optional

import httpx

from config import get_settings
from pipeline.models import ClassifiedOpportunity, RawOpportunity

logger = logging.getLogger(__name__)

TARGET_SKILLS = [
    "Java",
    "Spring Boot",
    "Python",
    "SQL",
    "PostgreSQL",
    "HTML",
    "CSS",
    "Bootstrap",
    "REST API",
    "Full Stack",
]

CLASSIFIER_SYSTEM_PROMPT = """You are an expert job eligibility classifier for an MCA final-year student in India (graduating 2026-2027) with skills in Java, Spring Boot, Python, SQL, PostgreSQL, HTML, CSS, Bootstrap, REST API, Full Stack.
Analyze the job posting and return ONLY valid JSON matching this exact schema:
{
  "category": "INTERNSHIP | JOB | WALK_IN | STARTUP",
  "mca_eligible": true,
  "final_year_status": "ELIGIBLE | UNCLEAR | NOT_ELIGIBLE",
  "location_type": "REMOTE | HYBRID | ONSITE",
  "city_state": "string or null",
  "walkin_datetime": "string or null",
  "walkin_venue": "string or null",
  "experience_required": "string",
  "stipend_or_salary": "string (e.g. '₹25,000/month', '₹6-8 LPA', 'Unpaid', or 'Not mentioned')",
  "matched_skills": ["Java", "Spring Boot", "Python", "SQL"],
  "direct_apply_url": "string or null",
  "summary": "2-sentence crisp summary",
  "eligibility_reason": "Short proof from JD"
}
Rules:
- mca_eligible=true ONLY if MCA / CS-IT / Any Graduate / Fresher / Intern / Trainee is eligible AND it requires STRICTLY 0 years of prior full-time experience (Fresher / Student / Intern only).
- Set mca_eligible=false if the role is unpaid, zero stipend, or voluntary.
- Set mca_eligible=false for ANY sales, pre-sales, business development, customer support, technical support, IT support, helpdesk, service desk, BPO, call-center, talent acquisition, HR/recruiting, marketing, finance, operations, or non-software role.
- experience_required should be "Fresher (0 yrs)" for 0-experience/intern roles, or state the exact requirement from the JD.
- final_year_status="ELIGIBLE" if it explicitly mentions final-year / 2026-2027 batch / pursuing MCA / 6-month internship.
- final_year_status="UNCLEAR" if it mentions MCA/B.Tech/BCA/Fresher without specifying graduation year.
- final_year_status="NOT_ELIGIBLE" if it explicitly requires completed degree certificate / immediate full-time joiners only (2024/2025 passed out only).
- category="WALK_IN" for walk-in drives, off-campus drives, or pooled campus drives.
- category="STARTUP" for jobs or internships listed by startups, YC/seed-funded/pre-seed/Series A companies, or founding engineer/early-stage startup roles."""


class LLMClassifier:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._cache: Dict[str, ClassifiedOpportunity] = {}
        self._request_timestamps: List[float] = []
        self._lock = asyncio.Lock()

    @staticmethod
    def _content_hash(raw: RawOpportunity) -> str:
        payload = f"{raw.company_name}|{raw.title}|{raw.description[:1500]}".lower()
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    async def _throttle_rpm(self) -> None:
        max_rpm = max(1, self.settings.llm_max_rpm)
        async with self._lock:
            now = time.monotonic()
            self._request_timestamps = [t for t in self._request_timestamps if now - t < 60.0]
            if len(self._request_timestamps) >= max_rpm:
                sleep_for = 60.0 - (now - self._request_timestamps[0]) + 0.25
                if sleep_for > 0:
                    logger.debug("Throttling LLM RPM, sleeping %.2fs", sleep_for)
                    await asyncio.sleep(sleep_for)
            self._request_timestamps.append(time.monotonic())

    @staticmethod
    def _extract_skills(text: str) -> List[str]:
        found: List[str] = []
        lower = text.lower()
        for skill in TARGET_SKILLS:
            if skill.lower() in lower:
                found.append(skill)
        return found

    def _heuristic_fallback(self, raw: RawOpportunity) -> ClassifiedOpportunity:
        combined = f"{raw.title}\n{raw.description}".lower()

        if raw.category_hint:
            category = raw.category_hint
        elif re.search(
            r"seed[\s-]?funded|pre[\s-]?seed|series\s+a|y\s+combinator|\byc\b|early[\s-]?stage\s+startup|"
            r"founding\s+engineer|angel[\s-]?funded|startup",
            combined,
        ) or raw.primary_source in ("HackerNews", "YC / WorkAtAStartup", "Wellfound Startup", "Startup Radar"):
            category = "STARTUP"
        elif re.search(r"walk[\s-]?in|walkin|off[\s-]?campus|pooled\s+campus", combined):
            category = "WALK_IN"
        elif re.search(r"\bintern\b|\binternship\b|6[\s-]?month", combined):
            category = "INTERNSHIP"
        else:
            category = "JOB"

        if re.search(
            r"\b(sales|pre[\s-]?sales|business\s+development|business\s+growth|bd|bda|bde|sdr|bdr|partnerships?|alliances?|"
            r"client\s+acquisition|customer\s+acquisition|revenue|revops|outreach|founder'?s?\s+office|"
            r"support|help[\s-]?desk|service\s+desk|telecaller|bpo|customer\s+success|talent\s+acquisition|recruiter|recruitment|"
            r"human\s+resources|marketing|growth|seo|social\s+media|content\s+writer|graphic\s+design|operations|finance|accounting)\b",
            f"{raw.title}\n{raw.description}",
            re.IGNORECASE,
        ):
            return ClassifiedOpportunity(
                category="JOB",
                mca_eligible=False,
                final_year_status="NOT_ELIGIBLE",
                location_type="ONSITE",
                experience_required="Fresher (0 yrs)",
                stipend_or_salary="Not mentioned",
                matched_skills=[],
                summary=f"{raw.title} at {raw.company_name}",
                eligibility_reason="Excluded: sales or support role.",
            )

        if re.search(r"final[\s-]?year|2026|2027|pursuing\s+mca|6[\s-]?month\s+intern", combined):
            fy_status = "ELIGIBLE"
            reason = "Mentions final-year / 2026-2027 batch / pursuing / 6-month internship."
        elif re.search(r"passed\s+out\s+only|completed\s+degree|2024\s+batch\s+only|immediate\s+full[\s-]?time", combined):
            fy_status = "NOT_ELIGIBLE"
            reason = "Requires completed degree or earlier graduated batch."
        else:
            fy_status = "UNCLEAR"
            reason = "Mentions fresher/CS-IT/MCA without explicit graduation year."

        loc_type = "REMOTE" if (raw.is_remote or "remote" in combined) else (
            "HYBRID" if "hybrid" in combined else "ONSITE"
        )

        stipend = raw.stipend_or_salary
        if re.search(r"\bunpaid\b|\bno\s+stipend\b|\bwithout\s+stipend\b|\bvoluntary\b", combined):
            return ClassifiedOpportunity(
                category="INTERNSHIP",
                mca_eligible=False,
                final_year_status="NOT_ELIGIBLE",
                location_type="ONSITE",
                experience_required="Fresher (0 yrs)",
                stipend_or_salary="Unpaid",
                matched_skills=[],
                summary=f"{raw.title} at {raw.company_name}",
                eligibility_reason="Excluded: unpaid internship/role.",
            )
        if not stipend:
            m_inr = re.search(
                r"(?:₹|rs\.?|inr)\s*[\d,]+(?:\s*[-–to]+\s*(?:₹|rs\.?|inr)?\s*[\d,]+)?\s*(?:/\s*(?:month|mo|yr|year|annum)|k\s*/?\s*mo(?:nth)?|lpa)?",
                combined,
                re.IGNORECASE,
            )
            m_lpa = re.search(r"\b\d+(?:\.\d+)?\s*(?:[-–to]+\s*\d+(?:\.\d+)?)?\s*lpa\b", combined, re.IGNORECASE)
            m_k = re.search(r"\b\d{1,3}k\s*(?:[-–to]+\s*\d{1,3}k)?\s*/\s*(?:mo|month)\b", combined, re.IGNORECASE)
            if m_inr:
                stipend = m_inr.group(0).strip()
            elif m_lpa:
                stipend = m_lpa.group(0).strip().upper()
            elif m_k:
                stipend = f"₹{m_k.group(0).strip()}"
            else:
                stipend = "Not mentioned"

        if re.search(
            r"(?<!0[\s\-–])\b([1-9]|[1-4][0-9])\s*\+?\s*(?:[-–to]+\s*[1-9][0-9]?\s*)?(?:years?|yrs?)\s+(?:\w+\s+){0,3}(?:experience|exp)\b|"
            r"\b(?:experience|exp)\s*[:\-–]?\s*(?:of\s+)?(?:min\.?|minimum|at\s+least)?\s*([1-9]|[1-4][0-9])\s*\+?\s*(?:years?|yrs?)\b|"
            r"\b(?:minimum|min\.?|at\s+least|requires?|required|with)\s+(?:of\s+)?([1-9]|[1-4][0-9])\s*\+?\s*(?:years?|yrs?)\b|"
            r"\b([1-9]|[1-4][0-9])\+\s*(?:years?|yrs?)\b",
            combined,
        ):
            return ClassifiedOpportunity(
                category="JOB",
                mca_eligible=False,
                final_year_status="NOT_ELIGIBLE",
                location_type="ONSITE",
                experience_required="1+ years",
                matched_skills=[],
                summary=f"{raw.title} at {raw.company_name}",
                eligibility_reason="Requires 1+ years of prior experience.",
            )

        return ClassifiedOpportunity(
            category=category,
            mca_eligible=True,
            final_year_status=fy_status,
            location_type=loc_type,
            city_state=None if loc_type == "REMOTE" else (raw.location or "India"),
            experience_required="Fresher (0 yrs)",
            stipend_or_salary=stipend,
            matched_skills=self._extract_skills(f"{raw.title} {raw.description}"),
            direct_apply_url=raw.apply_url or raw.source_url,
            summary=f"{raw.title} at {raw.company_name} ({loc_type}). Sourced via {raw.primary_source}.",
            eligibility_reason=reason,
        )

    async def _call_gemini(self, prompt: str) -> str:
        endpoint = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.settings.gemini_model}:generateContent"
        )
        headers = {"x-goog-api-key": self.settings.gemini_api_key}
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0.1,
            },
        }
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(endpoint, headers=headers, json=payload)
            if resp.status_code == 429:
                raise httpx.HTTPStatusError("429 Rate Limit", request=resp.request, response=resp)
            resp.raise_for_status()
            data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]

    async def _call_openai_compat(self, prompt: str) -> str:
        base = self.settings.openai_compat_base_url.rstrip("/")
        url = f"{base}/chat/completions"
        headers = {"Authorization": f"Bearer {self.settings.openai_compat_api_key}"}
        payload = {
            "model": self.settings.openai_compat_model,
            "messages": [
                {"role": "system", "content": CLASSIFIER_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.1,
        }
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            if resp.status_code == 429:
                raise httpx.HTTPStatusError("429 Rate Limit", request=resp.request, response=resp)
            resp.raise_for_status()
            data = resp.json()
        return data["choices"][0]["message"]["content"]

    async def classify(self, raw: RawOpportunity) -> ClassifiedOpportunity:
        c_hash = self._content_hash(raw)
        if c_hash in self._cache:
            return self._cache[c_hash]

        use_gemini = self.settings.llm_provider == "gemini" and bool(self.settings.gemini_api_key)
        use_openai = self.settings.llm_provider != "gemini" and bool(self.settings.openai_compat_api_key)

        if not (use_gemini or use_openai):
            res = self._heuristic_fallback(raw)
            self._cache[c_hash] = res
            return res

        user_prompt = (
            f"{CLASSIFIER_SYSTEM_PROMPT}\n\n"
            f"Title: {raw.title}\n"
            f"Company: {raw.company_name}\n"
            f"Location: {raw.location or ('Remote' if raw.is_remote else 'India')}\n"
            f"Apply URL: {raw.apply_url or raw.source_url or 'N/A'}\n"
            f"Source: {raw.primary_source}\n"
            f"Description:\n{raw.description[:3500]}"
        )

        # Exponential backoff on HTTP 429
        delay = 2.0
        for attempt in range(4):
            try:
                await self._throttle_rpm()
                raw_json = (
                    await self._call_gemini(user_prompt)
                    if use_gemini
                    else await self._call_openai_compat(user_prompt)
                )
                parsed = json.loads(raw_json)
                if not parsed.get("direct_apply_url"):
                    parsed["direct_apply_url"] = raw.apply_url or raw.source_url
                result = ClassifiedOpportunity(**parsed)
                self._cache[c_hash] = result
                return result
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 429 and attempt < 3:
                    logger.warning("LLM 429 rate-limited; backing off %.1fs", delay)
                    await asyncio.sleep(delay)
                    delay *= 2.0
                    continue
                logger.warning("LLM HTTP error, using heuristic fallback: %s", exc)
                break
            except Exception as exc:
                logger.warning("LLM classification error, using heuristic fallback: %s", exc)
                break

        res = self._heuristic_fallback(raw)
        self._cache[c_hash] = res
        return res
