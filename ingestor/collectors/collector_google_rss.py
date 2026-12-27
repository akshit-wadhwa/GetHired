import asyncio
import logging
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import List
from urllib.parse import quote_plus

import feedparser
import httpx

from pipeline.models import RawOpportunity

logger = logging.getLogger(__name__)

# Targeted Google News / Search RSS dorks for fresh Indian MCA/Fresher/Intern/Walk-in postings
GOOGLE_RSS_QUERIES = [
    '("MCA" OR "B.Tech" OR "BCA") ("fresher" OR "intern" OR "off campus") "software" India when:3d',
    '("walk in" OR "walk-in" OR "pooled campus") ("software" OR "developer" OR "Java" OR "Python") India when:3d',
    '(site:boards.greenhouse.io OR site:jobs.lever.co OR site:jobs.ashbyhq.com) ("India" OR "Remote") ("intern" OR "fresher" OR "junior" OR "new grad") when:7d',
    '(site:myworkdayjobs.com OR site:jobs.smartrecruiters.com OR site:apply.workable.com) ("India" OR "Remote") ("intern" OR "fresher" OR "graduate" OR "trainee") when:7d',
    'site:wellfound.com ("India" OR "Remote") ("intern" OR "software" OR "developer" OR "fresher") when:7d',
    'site:internshala.com ("Java" OR "Python" OR "Spring Boot" OR "Full Stack" OR "Backend" OR "Web Development") when:3d',
    'site:unstop.com ("software" OR "developer" OR "intern" OR "off campus" OR "MCA") when:7d',
    '(site:cutshort.io OR site:instahyre.com OR site:hirist.tech OR site:cuvette.tech) ("fresher" OR "intern" OR "junior" OR "Java" OR "Python") when:7d',
    '(site:naukri.com OR site:foundit.in OR site:shine.com) ("MCA" OR "fresher" OR "software intern" OR "GET") India when:3d',
    '("Bengaluru" OR "Hyderabad" OR "Pune" OR "Noida" OR "Gurugram" OR "Chennai") ("MCA" OR "software intern" OR "GET" OR "fresher") ("Java" OR "Python" OR "Full Stack") when:3d',
    '("6 month internship" OR "final year" OR "2026 batch" OR "2027 batch") ("MCA" OR "software" OR "backend" OR "full stack") India when:7d',
    '("off campus drive" OR "hiring 2026" OR "hiring 2027") ("MCA" OR "software engineer") India when:3d',
]


def _is_recent_rfc822(published: str, max_days: int = 5) -> bool:
    if not published:
        return True
    try:
        dt = parsedate_to_datetime(published)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - dt) <= timedelta(days=max_days)
    except Exception:
        return True


def _fetch_google_rss_sync() -> List[RawOpportunity]:
    items: List[RawOpportunity] = []
    for q in GOOGLE_RSS_QUERIES:
        url = f"https://news.google.com/rss/search?q={quote_plus(q)}&hl=en-IN&gl=IN&ceid=IN:en"
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:15]:
                if not _is_recent_rfc822(entry.get("published", ""), max_days=5):
                    continue
                title = (entry.get("title") or "").strip()
                link = (entry.get("link") or "").strip()
                summary = (entry.get("summary") or "").strip()
                source_title = (entry.get("source") or {}).get("title", "Google Search")
                if not title or not link or not _is_valid_job_url(link):
                    continue
                items.append(
                    RawOpportunity(
                        title=title[:250],
                        company_name=source_title[:120] or "Google Discovery",
                        description=f"{title}\n{summary}",
                        location="India",
                        is_remote="remote" in f"{title} {summary}".lower(),
                        apply_url=link,
                        source_url=link,
                        primary_source="Google Search",
                    )
                )
        except Exception as exc:
            logger.debug("Google RSS query failed: %s", exc)
    return items


async def _fetch_remotive(client: httpx.AsyncClient) -> List[RawOpportunity]:
    url = "https://remotive.com/api/remote-jobs?category=software-dev&limit=30"
    resp = await client.get(url)
    if resp.status_code != 200:
        return []
    jobs = resp.json().get("jobs", [])
    out: List[RawOpportunity] = []
    cutoff = datetime.now(timezone.utc) - timedelta(days=5)
    for j in jobs:
        pub = j.get("publication_date")
        if pub:
            try:
                dt = datetime.fromisoformat(pub.replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                if dt < cutoff:
                    continue
            except Exception:
                pass
        loc = (j.get("candidate_required_location") or "").lower()
        if loc and not any(k in loc for k in ("worldwide", "anywhere", "india", "apac", "asia")):
            continue
        out.append(
            RawOpportunity(
                title=j.get("title", ""),
                company_name=j.get("company_name", "Remote Co"),
                description=j.get("description", "")[:3500],
                location="Remote",
                is_remote=True,
                apply_url=j.get("url"),
                source_url=j.get("url"),
                primary_source="Remotive",
                stipend_or_salary=j.get("salary") or None,
            )
        )
    return out


async def _fetch_arbeitnow(client: httpx.AsyncClient) -> List[RawOpportunity]:
    url = "https://www.arbeitnow.com/api/job-board-api"
    resp = await client.get(url)
    if resp.status_code != 200:
        return []
    jobs = resp.json().get("data", [])
    out: List[RawOpportunity] = []
    cutoff = datetime.now(timezone.utc) - timedelta(days=5)
    for j in jobs[:50]:
        created_at = j.get("created_at")
        if created_at:
            try:
                dt = datetime.fromtimestamp(int(created_at), tz=timezone.utc)
                if dt < cutoff:
                    continue
            except Exception:
                pass
        is_rem = bool(j.get("remote"))
        loc = j.get("location") or ""
        if not (is_rem or "india" in loc.lower()):
            continue
        out.append(
            RawOpportunity(
                title=j.get("title", ""),
                company_name=j.get("company_name", "Remote Co"),
                description=j.get("description", "")[:3500],
                location="Remote" if is_rem else loc,
                is_remote=is_rem,
                apply_url=j.get("url"),
                source_url=j.get("url"),
                primary_source="Arbeitnow",
            )
        )
    return out


BING_RSS_QUERIES = [
    'site:internshala.com/internship/detail ("java" OR "python" OR "full stack" OR "backend" OR "software")',
    'site:unstop.com/jobs OR site:unstop.com/internships ("software" OR "developer" OR "MCA" OR "fresher")',
    'site:wellfound.com/jobs ("India" OR "Remote") ("intern" OR "software" OR "fresher")',
    'site:boards.greenhouse.io OR site:jobs.lever.co OR site:jobs.ashbyhq.com ("India" OR "Remote") ("intern" OR "fresher" OR "new grad")',
    'site:naukri.com/job-listings ("MCA" OR "software intern" OR "fresher developer" OR "walk in")',
    'site:linkedin.com/jobs/view ("India" OR "Remote") ("MCA" OR "software intern" OR "fresher developer")',
]


ALLOWED_JOB_URL_FRAGMENTS = (
    "boards.greenhouse.io/",
    "jobs.lever.co/",
    "jobs.ashbyhq.com/",
    "myworkdayjobs.com/",
    "jobs.smartrecruiters.com/",
    "apply.workable.com/",
    "wellfound.com/jobs/",
    "internshala.com/internship/detail/",
    "internshala.com/job/detail/",
    "unstop.com/jobs/",
    "unstop.com/internships/",
    "naukri.com/job-listings",
    "linkedin.com/jobs/view/",
    "indeed.com/viewjob",
    "glassdoor.co.in/job-listing/",
    "cutshort.io/job/",
    "cuvette.tech/",
)


def _is_valid_job_url(url: str) -> bool:
    low = (url or "").lower()
    return any(frag in low for frag in ALLOWED_JOB_URL_FRAGMENTS)


def _fetch_bing_rss_sync() -> List[RawOpportunity]:
    items: List[RawOpportunity] = []
    for q in BING_RSS_QUERIES:
        url = f"https://www.bing.com/search?q={quote_plus(q)}&format=rss"
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:15]:
                title = (entry.get("title") or "").strip()
                link = (entry.get("link") or "").strip()
                summary = (entry.get("summary") or "").strip()
                if not title or not link or not _is_valid_job_url(link):
                    continue
                items.append(
                    RawOpportunity(
                        title=title[:250],
                        company_name="Web Search",
                        description=f"{title}\n{summary}",
                        location="India",
                        is_remote="remote" in f"{title} {summary}".lower(),
                        apply_url=link,
                        source_url=link,
                        primary_source="Bing Search",
                    )
                )
        except Exception as exc:
            logger.debug("Bing RSS query failed: %s", exc)
    return items


async def run_google_rss_collector(queue: asyncio.Queue) -> None:
    logger.info("Collector F (Google + Bing Search RSS + Remote Boards) started.")
    while True:
        try:
            rss_items = await asyncio.to_thread(_fetch_google_rss_sync)
            bing_items = await asyncio.to_thread(_fetch_bing_rss_sync)
            for item in rss_items + bing_items:
                await queue.put(item)

            async with httpx.AsyncClient(timeout=15.0) as client:
                rem_res, arb_res = await asyncio.gather(
                    _fetch_remotive(client),
                    _fetch_arbeitnow(client),
                    return_exceptions=True,
                )
                extra = 0
                for res in (rem_res, arb_res):
                    if isinstance(res, list):
                        for item in res:
                            await queue.put(item)
                            extra += 1

            logger.info(
                "Search RSS & Remote Boards cycle complete -> %d Google + %d Bing + %d remote items",
                len(rss_items),
                len(bing_items),
                extra,
            )
        except Exception as exc:
            logger.error("Collector F (Search RSS) error: %s", exc)

        await asyncio.sleep(3 * 60)
