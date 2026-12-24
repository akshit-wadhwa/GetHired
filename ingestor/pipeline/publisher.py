import logging
from typing import Any, Dict, List
import httpx

from config import get_settings
from pipeline.models import ClassifiedOpportunity, RawOpportunity

logger = logging.getLogger(__name__)


class BackendPublisher:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = self.settings.backend_api_url.rstrip("/")
        self.headers = {"X-Ingest-Key": self.settings.internal_ingest_key}

    async def publish_batch(
        self, items: List[tuple[RawOpportunity, ClassifiedOpportunity]]
    ) -> Dict[str, Any]:
        if not items:
            return {"created": 0, "merged": 0, "skipped_not_eligible": 0}

        payload = []
        for raw, cls in items:
            if not cls.mca_eligible:
                continue
            payload.append(
                {
                    "title": raw.title,
                    "company_name": raw.company_name,
                    "category": cls.category,
                    "mca_eligible": cls.mca_eligible,
                    "final_year_status": cls.final_year_status,
                    "location_type": cls.location_type,
                    "city_state": cls.city_state,
                    "walkin_datetime": cls.walkin_datetime,
                    "walkin_venue": cls.walkin_venue,
                    "experience_required": cls.experience_required,
                    "stipend_or_salary": cls.stipend_or_salary,
                    "matched_skills": cls.matched_skills,
                    "direct_apply_url": cls.direct_apply_url or raw.apply_url,
                    "source_url": raw.source_url,
                    "primary_source": raw.primary_source,
                    "summary": cls.summary,
                    "eligibility_reason": cls.eligibility_reason,
                    "raw_text": raw.description[:4000] if raw.description else None,
                }
            )

        if not payload:
            return {"created": 0, "merged": 0, "skipped_not_eligible": len(items)}

        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{self.base_url}/api/v1/ingest/opportunities",
                headers=self.headers,
                json=payload,
            )
            resp.raise_for_status()
            return resp.json()

    async def log_run(
        self,
        source_name: str,
        status: str,
        raw_count: int,
        stage1_passed: int,
        stage2_eligible: int,
        merged_count: int,
        duration_ms: int,
        error_message: str | None = None,
    ) -> None:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                await client.post(
                    f"{self.base_url}/api/v1/ingest/logs",
                    headers=self.headers,
                    json={
                        "source_name": source_name,
                        "status": status,
                        "raw_count": raw_count,
                        "stage1_passed": stage1_passed,
                        "stage2_eligible": stage2_eligible,
                        "merged_count": merged_count,
                        "duration_ms": duration_ms,
                        "error_message": error_message,
                    },
                )
        except Exception as exc:
            logger.debug("Failed to post ingestion log: %s", exc)
