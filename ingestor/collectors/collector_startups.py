import asyncio
import logging
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import List
from urllib.parse import quote_plus

import feedparser

from pipeline.models import RawOpportunity

logger = logging.getLogger(__name__)

STARTUP_GOOGLE_QUERIES = [
    '(site:workatastartup.com OR site:ycombinator.com/companies) ("intern" OR "junior" OR "software" OR "full stack") ("India" OR "Remote") when:7d',
    'site:wellfound.com/jobs ("Seed" OR "Series A" OR "Pre-seed" OR "Founding") ("India" OR "Remote") ("intern" OR "software" OR "developer") when:7d',
    '("seed funded" OR "pre-seed" OR "seed round" OR "angel round" OR "backed by") ("startup" OR "India") ("hiring" OR "intern" OR "software engineer" OR "developer") when:7d',
    '("YC" OR "Antler" OR "Peak XV" OR "Accel" OR "Sequoia" OR "100X.VC" OR "Surge") ("hiring" OR "intern" OR "software" OR "founding engineer") ("India" OR "Remote") when:14d',
    '(site:inc42.com OR site:yourstory.com OR site:entrackr.com) ("seed" OR "pre-seed" OR "raises") ("hiring" OR "tech" OR "AI" OR "SaaS") when:7d',
    '(site:cuvette.tech OR site:internshala.com OR site:cutshort.io OR site:instahyre.com) ("startup" OR "seed" OR "early stage" OR "funded") ("software" OR "full stack" OR "backend" OR "Java" OR "Python") when:7d',
]

STARTUP_BING_QUERIES = [
    'site:workatastartup.com/jobs ("intern" OR "engineer" OR "remote" OR "India")',
    'site:wellfound.com/jobs ("Seed" OR "Series A" OR "Pre-seed" OR "startup") ("India" OR "Remote") ("intern" OR "developer" OR "software")',
    '("seed funded" OR "pre-seed" OR "y combinator" OR "angel funded") ("software intern" OR "junior developer" OR "founding engineer" OR "software engineer") ("India" OR "Remote")',
    'site:cuvette.tech/app/public/jobs ("software" OR "full stack" OR "backend" OR "intern")',
]


def _is_recent_rfc822(published: str, max_days: int = 7) -> bool:
    if not published:
        return True
    try:
        dt = parsedate_to_datetime(published)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - dt) <= timedelta(days=max_days)
    except Exception:
        return True


def _fetch_startup_feeds_sync() -> List[RawOpportunity]:
    items: List[RawOpportunity] = []

    for q in STARTUP_GOOGLE_QUERIES:
        url = f"https://news.google.com/rss/search?q={quote_plus(q)}&hl=en-IN&gl=IN&ceid=IN:en"
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:15]:
                if not _is_recent_rfc822(entry.get("published", ""), max_days=7):
                    continue
                title = (entry.get("title") or "").strip()
                link = (entry.get("link") or "").strip()
                summary = (entry.get("summary") or "").strip()
                src = (entry.get("source") or {}).get("title", "Startup Radar")
                if not title or not link:
                    continue
                low_link = link.lower()
                if not any(
                    d in low_link
                    for d in (
                        "workatastartup.com/jobs",
                        "wellfound.com/jobs",
                        "cuvette.tech",
                        "internshala.com/internship/detail",
                        "internshala.com/job/detail",
                        "cutshort.io/job",
                        "instahyre.com/job",
                        "boards.greenhouse.io/",
                        "jobs.lever.co/",
                        "jobs.ashbyhq.com/",
                    )
                ):
                    continue
                items.append(
                    RawOpportunity(
                        title=title[:250],
                        company_name=src[:120] or "Funded Startup",
                        description=f"{title}\n{summary}",
                        location="Remote" if "remote" in f"{title} {summary}".lower() else "India",
                        is_remote="remote" in f"{title} {summary}".lower(),
                        apply_url=link,
                        source_url=link,
                        primary_source="Startup Radar",
                        category_hint="STARTUP",
                    )
                )
        except Exception as exc:
            logger.debug("Startup Google RSS error: %s", exc)

    for q in STARTUP_BING_QUERIES:
        url = f"https://www.bing.com/search?q={quote_plus(q)}&format=rss"
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:15]:
                title = (entry.get("title") or "").strip()
                link = (entry.get("link") or "").strip()
                summary = (entry.get("summary") or "").strip()
                if not title or not link:
                    continue
                low_link = link.lower()
                if not any(
                    d in low_link
                    for d in (
                        "workatastartup.com/jobs",
                        "wellfound.com/jobs",
                        "cuvette.tech",
                        "internshala.com/internship/detail",
                        "internshala.com/job/detail",
                        "cutshort.io/job",
                        "instahyre.com/job",
                        "boards.greenhouse.io/",
                        "jobs.lever.co/",
                        "jobs.ashbyhq.com/",
                    )
                ):
                    continue
                items.append(
                    RawOpportunity(
                        title=title[:250],
                        company_name="Early-Stage Startup",
                        description=f"{title}\n{summary}",
                        location="Remote" if "remote" in f"{title} {summary}".lower() else "India",
                        is_remote="remote" in f"{title} {summary}".lower(),
                        apply_url=link,
                        source_url=link,
                        primary_source="Wellfound Startup",
                        category_hint="STARTUP",
                    )
                )
        except Exception as exc:
            logger.debug("Startup Bing RSS error: %s", exc)

    return items


async def run_startups_collector(queue: asyncio.Queue) -> None:
    logger.info("Collector H (Seed/Early-Stage Startups) started.")
    while True:
        try:
            items = await asyncio.to_thread(_fetch_startup_feeds_sync)
            for item in items:
                await queue.put(item)
            logger.info("Startups collector cycle complete -> %d candidate startup roles", len(items))
        except Exception as exc:
            logger.error("Collector H (Startups) error: %s", exc)

        await asyncio.sleep(3 * 60)
