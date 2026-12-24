import asyncio
import logging
import random
from datetime import date, datetime, timedelta
from typing import List

from config import get_settings
from pipeline.models import RawOpportunity

logger = logging.getLogger(__name__)

# Query matrix: separate India & Remote queries; never combine hours_old with is_remote/job_type on Indeed
INDIA_QUERIES = [
    "software developer fresher",
    "software engineer intern",
    "java developer fresher",
    "spring boot developer fresher",
    "python developer intern",
    "backend developer intern",
    "full stack developer intern",
    "react node developer intern",
    "mern stack developer intern",
    "data analyst intern python sql",
    "graduate engineer trainee",
    "trainee software engineer",
    "associate software engineer",
    "web developer intern",
    "MCA fresher",
    "6 month software internship",
    "walk in drive software developer",
    "TCS Infosys Wipro Cognizant Accenture fresher",
    "mass hiring software fresher india",
    "startup software developer intern india",
]

REMOTE_QUERIES = [
    "software developer intern remote",
    "junior software engineer remote",
    "python java developer remote",
    "full stack developer intern remote",
]

GOOGLE_JOBS_QUERIES = [
    "software engineer intern india",
    "software developer fresher india",
    "java spring boot python fresher india",
    "full stack developer intern remote india",
    "off campus drive software developer india",
]


def _clean_str(val) -> str:
    if val is None:
        return ""
    s = str(val).strip()
    if s.lower() in ("nan", "none", "null", "nat"):
        return ""
    return s


def _scrape_sync(
    site_names: List[str],
    search_term: str,
    location: str,
    is_remote: bool,
    hours_old: int | None,
    results_wanted: int,
    proxies: List[str],
    google_search_term: str | None = None,
) -> List[RawOpportunity]:
    from jobspy import scrape_jobs

    kwargs = {
        "site_name": site_names,
        "search_term": search_term,
        "location": location,
        "results_wanted": results_wanted,
        "country_indeed": "India",
    }
    if google_search_term:
        kwargs["google_search_term"] = google_search_term
    if is_remote:
        kwargs["is_remote"] = True
    if hours_old is not None:
        kwargs["hours_old"] = hours_old
    if proxies:
        kwargs["proxies"] = proxies

    df = scrape_jobs(**kwargs)
    items: List[RawOpportunity] = []
    if df is None or df.empty:
        return items

    for _, row in df.iterrows():
        date_posted = row.get("date_posted")
        if date_posted is not None and str(date_posted) not in ("", "NaT", "None", "nan"):
            try:
                dp = date_posted if isinstance(date_posted, date) else datetime.fromisoformat(str(date_posted)[:10]).date()
                if (date.today() - dp) > timedelta(days=get_settings().jobspy_max_age_days):
                    continue
            except Exception:
                pass

        title = _clean_str(row.get("title"))
        company = _clean_str(row.get("company"))
        if not title or not company:
            continue
        direct_url = _clean_str(row.get("job_url_direct"))
        job_url = _clean_str(row.get("job_url"))
        url = direct_url if direct_url.startswith("http") else job_url
        source_site = (_clean_str(row.get("site")) or "JobSpy").capitalize()
        loc = _clean_str(row.get("location"))
        desc = _clean_str(row.get("description"))

        stipend = None
        min_amt = row.get("min_amount")
        max_amt = row.get("max_amount")
        currency = row.get("currency") or "INR"
        interval = row.get("interval") or ""
        if min_amt is not None and str(min_amt) not in ("", "nan", "None"):
            try:
                mn = int(float(min_amt))
                mx = int(float(max_amt)) if max_amt is not None and str(max_amt) not in ("", "nan", "None") else None
                sym = "₹" if str(currency).upper() == "INR" else f"{currency} "
                amt_str = f"{sym}{mn:,}" + (f" - {sym}{mx:,}" if mx and mx != mn else "")
                stipend = f"{amt_str}/{interval}" if interval else amt_str
            except Exception:
                pass

        items.append(
            RawOpportunity(
                title=title,
                company_name=company,
                description=desc,
                location=loc or ("Remote" if is_remote else "India"),
                is_remote=bool(is_remote or row.get("is_remote")),
                apply_url=url or None,
                source_url=job_url or None,
                primary_source=source_site,
                stipend_or_salary=stipend,
            )
        )
    return items


async def run_jobspy_collector(queue: asyncio.Queue) -> None:
    settings = get_settings()
    if not settings.jobspy_enabled:
        logger.info("Collector A (JobSpy) disabled.")
        return

    logger.info("Collector A (JobSpy) started.")
    while True:
        try:
            # 1. India location queries (hours_old=2, no is_remote/job_type on Indeed)
            for query in INDIA_QUERIES:
                try:
                    batch = await asyncio.to_thread(
                        _scrape_sync,
                        ["naukri", "linkedin", "indeed", "glassdoor"],
                        query,
                        "India",
                        False,
                        settings.jobspy_hours_old,
                        settings.jobspy_results_wanted,
                        settings.proxy_list,
                    )
                    for item in batch:
                        await queue.put(item)
                    logger.info("JobSpy India query '%s' -> %d raw items", query, len(batch))
                except Exception as exc:
                    logger.warning("JobSpy India query '%s' failed: %s", query, exc)
                await asyncio.sleep(random.uniform(4.0, 10.0))

            # 2. Remote queries: keep Indeed separate without hours_old to avoid JobSpy quirk
            for query in REMOTE_QUERIES:
                try:
                    batch_non_indeed = await asyncio.to_thread(
                        _scrape_sync,
                        ["linkedin", "naukri", "glassdoor"],
                        query,
                        "India",
                        True,
                        settings.jobspy_hours_old,
                        settings.jobspy_results_wanted,
                        settings.proxy_list,
                    )
                    for item in batch_non_indeed:
                        await queue.put(item)

                    # Indeed remote call WITHOUT hours_old
                    batch_indeed = await asyncio.to_thread(
                        _scrape_sync,
                        ["indeed"],
                        query,
                        "India",
                        True,
                        None,
                        15,
                        settings.proxy_list,
                    )
                    for item in batch_indeed:
                        await queue.put(item)
                except Exception as exc:
                    logger.warning("JobSpy Remote query '%s' failed: %s", query, exc)
                await asyncio.sleep(random.uniform(5.0, 12.0))

            # 3. Google Jobs aggregator (aggregates Wellfound, Internshala, Unstop, LinkedIn, Naukri, Indeed, company sites)
            for gq in GOOGLE_JOBS_QUERIES:
                try:
                    batch_g = await asyncio.to_thread(
                        _scrape_sync,
                        ["google"],
                        gq,
                        "India",
                        False,
                        settings.jobspy_hours_old,
                        settings.jobspy_results_wanted,
                        settings.proxy_list,
                        gq,
                    )
                    for item in batch_g:
                        await queue.put(item)
                    logger.info("JobSpy Google Jobs '%s' -> %d raw items", gq, len(batch_g))
                except Exception as exc:
                    logger.warning("JobSpy Google Jobs '%s' failed: %s", gq, exc)
                await asyncio.sleep(random.uniform(3.0, 7.0))

        except Exception as exc:
            logger.error("Collector A (JobSpy) loop error: %s", exc)

        jitter = random.uniform(30, 120)
        await asyncio.sleep(settings.jobspy_interval_minutes * 60 + jitter)
