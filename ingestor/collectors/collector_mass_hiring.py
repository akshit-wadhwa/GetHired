import asyncio
import logging
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import List
from urllib.parse import quote_plus

import feedparser

from pipeline.models import RawOpportunity

logger = logging.getLogger(__name__)

MASS_HIRING_GOOGLE_QUERIES = [
    '("TCS NQT" OR "TCS Ninja" OR "TCS Digital" OR "TCS Prime") ("2026" OR "2027" OR "MCA" OR "fresher") when:7d',
    '("Infosys" OR "Wipro" OR "Cognizant" OR "Accenture" OR "Capgemini") ("off campus" OR "mass hiring" OR "fresher" OR "MCA" OR "GenC" OR "ASE" OR "Elite") when:7d',
    '("HCL" OR "Tech Mahindra" OR "LTIMindtree" OR "Mphasis" OR "Persistent" OR "Hexaware" OR "Coforge") ("fresher" OR "off campus" OR "GET" OR "MCA" OR "trainee") when:7d',
    '("Deloitte" OR "IBM" OR "DXC" OR "Virtusa" OR "Zoho") ("off campus" OR "fresher" OR "MCA" OR "Associate Software Engineer") when:7d',
]

MASS_HIRING_BING_QUERIES = [
    '("TCS NQT" OR "Infosys off campus" OR "Wipro Elite" OR "Cognizant GenC" OR "Accenture ASE") ("2026" OR "2027" OR "MCA" OR "fresher")',
    '("Capgemini" OR "HCL" OR "Tech Mahindra" OR "LTIMindtree" OR "Zoho") ("off campus drive" OR "fresher hiring") ("MCA" OR "B.Tech")',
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


def _fetch_mass_hiring_sync() -> List[RawOpportunity]:
    items: List[RawOpportunity] = []

    for q in MASS_HIRING_GOOGLE_QUERIES:
        url = f"https://news.google.com/rss/search?q={quote_plus(q)}&hl=en-IN&gl=IN&ceid=IN:en"
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:15]:
                if not _is_recent_rfc822(entry.get("published", ""), max_days=7):
                    continue
                title = (entry.get("title") or "").strip()
                link = (entry.get("link") or "").strip()
                summary = (entry.get("summary") or "").strip()
                src = (entry.get("source") or {}).get("title", "Mass Hiring")
                if not title or not link:
                    continue
                items.append(
                    RawOpportunity(
                        title=title[:250],
                        company_name=src[:120] or "Service-Based MNC",
                        description=f"{title}\n{summary}",
                        location="India",
                        is_remote=False,
                        apply_url=link,
                        source_url=link,
                        primary_source="Mass Hiring",
                    )
                )
        except Exception as exc:
            logger.debug("Mass Hiring Google RSS error: %s", exc)

    for q in MASS_HIRING_BING_QUERIES:
        url = f"https://www.bing.com/search?q={quote_plus(q)}&format=rss"
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:15]:
                title = (entry.get("title") or "").strip()
                link = (entry.get("link") or "").strip()
                summary = (entry.get("summary") or "").strip()
                if not title or not link:
                    continue
                items.append(
                    RawOpportunity(
                        title=title[:250],
                        company_name="Service-Based MNC",
                        description=f"{title}\n{summary}",
                        location="India",
                        is_remote=False,
                        apply_url=link,
                        source_url=link,
                        primary_source="Mass Hiring",
                    )
                )
        except Exception as exc:
            logger.debug("Mass Hiring Bing RSS error: %s", exc)

    return items


async def run_mass_hiring_collector(queue: asyncio.Queue) -> None:
    logger.info("Collector I (Service-Based Mass Hiring: TCS/Infosys/Wipro/Cognizant/Accenture) started.")
    while True:
        try:
            items = await asyncio.to_thread(_fetch_mass_hiring_sync)
            for item in items:
                await queue.put(item)
            logger.info("Mass Hiring collector cycle complete -> %d candidate drives", len(items))
        except Exception as exc:
            logger.error("Collector I (Mass Hiring) error: %s", exc)

        await asyncio.sleep(3 * 60)
