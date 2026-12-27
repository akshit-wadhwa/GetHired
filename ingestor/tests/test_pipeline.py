import pytest
from pipeline.models import RawOpportunity
from pipeline.stage1_regex import passes_stage1_filter
from pipeline.stage2_llm import LLMClassifier


def test_stage1_drops_senior_and_3plus_years():
    senior = RawOpportunity(
        title="Senior Software Engineer (Java)",
        company_name="Acme",
        description="MCA / B.Tech fresher welcome",
        primary_source="LinkedIn",
    )
    ok, _ = passes_stage1_filter(senior)
    assert ok is False

    exp3 = RawOpportunity(
        title="Software Engineer",
        company_name="Acme",
        description="Requires 3+ years experience in Java and Spring Boot. MCA.",
        primary_source="Naukri",
    )
    ok2, _ = passes_stage1_filter(exp3)
    assert ok2 is False

    exp1 = RawOpportunity(
        title="Software Developer (Fresher / Junior)",
        company_name="Acme",
        description="Minimum 1 year of experience in Java and SQL required. MCA/B.Tech.",
        primary_source="Naukri",
    )
    ok3, _ = passes_stage1_filter(exp1)
    assert ok3 is False

    accounting = RawOpportunity(
        title="Accounting Intern",
        company_name="Narwal Technologies",
        description="12 years accounting experience with US and Indian practices, B.Com/M.Com/MBA Finance, QuickBooks and Tally.",
        primary_source="Naukri",
    )
    ok4, _ = passes_stage1_filter(accounting)
    assert ok4 is False

    for bad_title in (
        "Technical Support Engineer (Fresher)",
        "Business Development Intern",
        "Pre-Sales Engineer Intern",
        "Customer Support Associate",
        "Talent Acquisition Intern",
        "Digital Marketing Intern",
        "HR Operations Trainee",
        "Business Growth Intern",
        "BD Associate",
    ):
        bad = RawOpportunity(
            title=bad_title,
            company_name="TestCorp",
            description="MCA / B.Tech fresher software IT SQL.",
            primary_source="Naukri",
        )
        ok_bad, _ = passes_stage1_filter(bad)
        assert ok_bad is False

    unpaid = RawOpportunity(
        title="Software Developer Intern",
        company_name="TestCorp",
        description="Unpaid internship for MCA/B.Tech students in Python and SQL.",
        primary_source="Internshala",
    )
    ok_unpaid, _ = passes_stage1_filter(unpaid)
    assert ok_unpaid is False

    for junk_title, junk_desc in [
        ("Connexion • Espace Privilège MCA", "mot de passe tiers payant"),
        ("SARIS - Login - edocket.mca.ac.mw", "Malawi college portal"),
        ("4,087 UP Conductor Posts Open — 26 Dec 2026", "Govt conductor recruitment"),
        ("Get the PPO Advantage - Internshala", "Marketing landing page"),
        ("Java Software | Oracle", "Download Java"),
    ]:
        junk = RawOpportunity(
            title=junk_title,
            company_name="Web Search",
            description=junk_desc,
            primary_source="Bing Search",
        )
        ok_junk, _ = passes_stage1_filter(junk)
        assert ok_junk is False


def test_stage1_keeps_mca_fresher_intern_walkin():
    intern = RawOpportunity(
        title="Backend Developer Intern (Java / Spring Boot)",
        company_name="Razorpay",
        description="6-month internship for final-year MCA 2027 batch.",
        primary_source="Greenhouse",
    )
    ok, _ = passes_stage1_filter(intern)
    assert ok is True


@pytest.mark.asyncio
async def test_stage2_heuristic_classification():
    clf = LLMClassifier()
    raw = RawOpportunity(
        title="Software Engineer Intern - 6 Months",
        company_name="Postman",
        description="Pursuing MCA 2027 batch. Skills: Java, Spring Boot, SQL, REST API.",
        location="Bengaluru",
        apply_url="https://boards.greenhouse.io/postman/jobs/123",
        primary_source="Greenhouse",
    )
    res = await clf.classify(raw)
    assert res.category == "INTERNSHIP"
    assert res.mca_eligible is True
    assert res.final_year_status == "ELIGIBLE"
    assert "Java" in res.matched_skills
    assert "Spring Boot" in res.matched_skills
