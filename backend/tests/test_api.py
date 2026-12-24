import os
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_gethired.db"
os.environ["INTERNAL_INGEST_KEY"] = "test-secret-key"

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app import models  # noqa: F401
from app.database import Base, engine
from app.main import app


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield


@pytest.mark.asyncio
async def test_ingest_dedup_and_referrals():
    transport = ASGITransport(app=app)
    headers = {"X-Ingest-Key": "test-secret-key"}
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 0. Verify unauthenticated ingest is rejected
        unauth = await client.post("/api/v1/ingest/opportunities", json=[])
        assert unauth.status_code == 401

        # 1. Ingest from LinkedIn first
        payload_1 = [
            {
                "title": "Software Engineer Intern (MCA 2027)",
                "company_name": "Razorpay",
                "category": "INTERNSHIP",
                "mca_eligible": True,
                "final_year_status": "ELIGIBLE",
                "location_type": "HYBRID",
                "city_state": "Bengaluru, Karnataka",
                "experience_required": "0-1 years",
                "matched_skills": ["Java", "Spring Boot", "SQL"],
                "direct_apply_url": "https://www.linkedin.com/jobs/view/12345",
                "primary_source": "LinkedIn",
                "summary": "6-month backend internship for final year MCA students.",
                "eligibility_reason": "Mentions MCA 2027 batch.",
            }
        ]
        res1 = await client.post("/api/v1/ingest/opportunities", json=payload_1, headers=headers)
        assert res1.status_code == 200
        assert res1.json()["created"] == 1
        opp_id = res1.json()["opportunities"][0]["id"]

        # 2. Ingest same role from Greenhouse -> should merge and upgrade direct_apply_url
        payload_2 = [
            {
                "title": "Software Engineer Intern (MCA 2027)",
                "company_name": "Razorpay",
                "category": "INTERNSHIP",
                "mca_eligible": True,
                "final_year_status": "ELIGIBLE",
                "location_type": "HYBRID",
                "city_state": "Bengaluru, Karnataka",
                "matched_skills": ["PostgreSQL"],
                "direct_apply_url": "https://boards.greenhouse.io/razorpay/jobs/999",
                "primary_source": "Greenhouse",
                "summary": "6-month backend internship.",
                "eligibility_reason": "Mentions MCA 2027 batch.",
            }
        ]
        res2 = await client.post("/api/v1/ingest/opportunities", json=payload_2, headers=headers)
        assert res2.status_code == 200
        assert res2.json()["merged"] == 1
        merged_opp = res2.json()["opportunities"][0]
        assert merged_opp["id"] == opp_id
        assert merged_opp["is_official_ats"] is True
        assert "greenhouse.io" in merged_opp["direct_apply_url"]
        assert set(merged_opp["sources_seen"]) == {"LinkedIn", "Greenhouse"}

        # 3. Draft referral message (verify <= 300 char connection_note)
        draft_res = await client.post(
            "/api/v1/referrals/draft",
            json={
                "opportunity_id": opp_id,
                "target_name": "Aarav",
                "target_type": "ALUMNI",
            },
        )
        assert draft_res.status_code == 200
        draft = draft_res.json()
        assert len(draft["connection_note"]) <= 300
        assert "Razorpay" in draft["cold_email_or_dm"]

        # 3b. Reject javascript: URI in referral profile_url
        bad_ref = await client.post(
            "/api/v1/referrals",
            json={
                "opportunity_id": opp_id,
                "contact_name": "XSS",
                "profile_url": "javascript:alert(1)",
                "contact_type": "ALUMNI",
            },
        )
        assert bad_ref.status_code == 422

        # 4. Create & update referral CRM
        ref_res = await client.post(
            "/api/v1/referrals",
            json={
                "opportunity_id": opp_id,
                "contact_name": "Aarav Verma",
                "profile_url": "https://linkedin.com/in/aarav",
                "contact_type": "ALUMNI",
                "status": "SENT",
            },
        )
        assert ref_res.status_code == 200
        assert ref_res.json()["follow_up_at"] is not None
