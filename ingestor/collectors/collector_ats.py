import asyncio
import logging
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
import yaml

from config import get_settings
from pipeline.models import RawOpportunity

logger = logging.getLogger(__name__)


def _is_recent_iso(dt_str: Optional[str], max_days: int) -> bool:
    if not dt_str:
        return True
    try:
        cleaned = dt_str.replace("Z", "+00:00")
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - dt) <= timedelta(days=max_days)
    except Exception:
        return True


def _is_recent_epoch_ms(ms: Optional[int | float], max_days: int) -> bool:
    if not ms:
        return True
    try:
        dt = datetime.fromtimestamp(float(ms) / 1000.0, tz=timezone.utc)
        return (datetime.now(timezone.utc) - dt) <= timedelta(days=max_days)
    except Exception:
        return True


def _is_recent_workday(posted_on: Optional[str], max_days: int) -> bool:
    if not posted_on:
        return True
    low = posted_on.lower()
    if "today" in low or "yesterday" in low:
        return True
    if "30+" in low:
        return False
    m = re.search(r"(\d+)\s+day", low)
    if m:
        return int(m.group(1)) <= max_days
    return True

INDIA_OR_REMOTE_KEYWORDS = (
    "india",
    "bengaluru",
    "bangalore",
    "hyderabad",
    "pune",
    "chennai",
    "mumbai",
    "gurgaon",
    "gurugram",
    "noida",
    "delhi",
    "kolkata",
    "remote",
    "anywhere",
)


def _is_india_or_remote(location: str) -> bool:
    loc = (location or "").lower()
    if not loc:
        return True
    return any(k in loc for k in INDIA_OR_REMOTE_KEYWORDS)


def _load_companies(path: str = "companies.yaml") -> Dict[str, Any]:
    p = Path(path)
    if not p.exists():
        return {}
    with p.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


async def _fetch_greenhouse(client: httpx.AsyncClient, slug: str, max_days: int) -> List[RawOpportunity]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
    resp = await client.get(url)
    if resp.status_code != 200:
        return []
    jobs = resp.json().get("jobs", [])
    out: List[RawOpportunity] = []
    for j in jobs:
        if not _is_recent_iso(j.get("updated_at") or j.get("first_published"), max_days):
            continue
        loc = (j.get("location") or {}).get("name", "")
        if not _is_india_or_remote(loc):
            continue
        out.append(
            RawOpportunity(
                title=j.get("title", ""),
                company_name=slug.capitalize(),
                description=j.get("content", "") or "",
                location=loc,
                is_remote="remote" in loc.lower(),
                apply_url=j.get("absolute_url"),
                source_url=j.get("absolute_url"),
                primary_source="Greenhouse",
            )
        )
    return out


async def _fetch_lever(client: httpx.AsyncClient, slug: str, max_days: int) -> List[RawOpportunity]:
    url = f"https://api.lever.co/v0/postings/{slug}?mode=json"
    resp = await client.get(url)
    if resp.status_code != 200:
        return []
    jobs = resp.json()
    out: List[RawOpportunity] = []
    for j in jobs:
        if not _is_recent_epoch_ms(j.get("createdAt"), max_days):
            continue
        cats = j.get("categories") or {}
        loc = cats.get("location") or ""
        if not _is_india_or_remote(loc):
            continue
        out.append(
            RawOpportunity(
                title=j.get("text", ""),
                company_name=slug.capitalize(),
                description=j.get("descriptionPlain", "") or "",
                location=loc,
                is_remote="remote" in loc.lower() or j.get("workplaceType") == "remote",
                apply_url=j.get("applyUrl") or j.get("hostedUrl"),
                source_url=j.get("hostedUrl"),
                primary_source="Lever",
            )
        )
    return out


async def _fetch_ashby(client: httpx.AsyncClient, slug: str, max_days: int) -> List[RawOpportunity]:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{slug}"
    resp = await client.get(url)
    if resp.status_code != 200:
        return []
    jobs = resp.json().get("jobs", [])
    out: List[RawOpportunity] = []
    for j in jobs:
        if not _is_recent_iso(j.get("publishedAt"), max_days):
            continue
        loc = j.get("location") or ""
        is_rem = bool(j.get("isRemote")) or "remote" in loc.lower()
        if not (_is_india_or_remote(loc) or is_rem):
            continue
        out.append(
            RawOpportunity(
                title=j.get("title", ""),
                company_name=slug.capitalize(),
                description=j.get("descriptionPlain", "") or "",
                location=loc or ("Remote" if is_rem else "India"),
                is_remote=is_rem,
                apply_url=j.get("applyUrl") or j.get("jobUrl"),
                source_url=j.get("jobUrl"),
                primary_source="Ashby",
            )
        )
    return out


async def _fetch_smartrecruiters(client: httpx.AsyncClient, company_id: str, max_days: int) -> List[RawOpportunity]:
    url = f"https://api.smartrecruiters.com/v1/companies/{company_id}/postings?limit=50"
    resp = await client.get(url)
    if resp.status_code != 200:
        return []
    jobs = resp.json().get("content", [])
    out: List[RawOpportunity] = []
    for j in jobs:
        if not _is_recent_iso(j.get("releasedDate"), max_days):
            continue
        loc_obj = j.get("location") or {}
        loc = ", ".join(filter(None, [loc_obj.get("city"), loc_obj.get("country")]))
        if not _is_india_or_remote(loc):
            continue
        job_id = j.get("id")
        apply_url = f"https://jobs.smartrecruiters.com/{company_id}/{job_id}" if job_id else None
        out.append(
            RawOpportunity(
                title=j.get("name", ""),
                company_name=company_id,
                description=j.get("jobAd", {}).get("sections", {}).get("jobDescription", {}).get("text", ""),
                location=loc,
                is_remote=bool(loc_obj.get("remote")),
                apply_url=apply_url,
                source_url=apply_url,
                primary_source="SmartRecruiters",
            )
        )
    return out


async def _fetch_workday(client: httpx.AsyncClient, entry: str, max_days: int) -> List[RawOpportunity]:
    # Format: "tenant|wd_instance|site_id|display_name"
    parts = entry.split("|")
    if len(parts) < 4:
        return []
    tenant, wd_instance, site_id, display_name = parts[0], parts[1], parts[2], parts[3]
    url = f"https://{tenant}.{wd_instance}.myworkdayjobs.com/wday/cxs/{tenant}/{site_id}/jobs"
    payload = {"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": "India intern fresher"}
    resp = await client.post(url, json=payload, headers={"Content-Type": "application/json"})
    if resp.status_code != 200:
        return []
    jobs = resp.json().get("jobPostings", [])
    out: List[RawOpportunity] = []
    for j in jobs:
        if not _is_recent_workday(j.get("postedOn"), max_days):
            continue
        loc = j.get("locationsText") or ""
        if not _is_india_or_remote(loc):
            continue
        ext_path = j.get("externalPath") or ""
        apply_url = f"https://{tenant}.{wd_instance}.myworkdayjobs.com/en-US/{site_id}{ext_path}"
        out.append(
            RawOpportunity(
                title=j.get("title", ""),
                company_name=display_name,
                description=f"{j.get('title', '')} at {display_name} ({loc})",
                location=loc,
                is_remote="remote" in loc.lower(),
                apply_url=apply_url,
                source_url=apply_url,
                primary_source="Workday",
            )
        )
    return out


async def run_ats_collector(queue: asyncio.Queue) -> None:
    settings = get_settings()
    if not settings.ats_enabled:
        logger.info("Collector B (Direct ATS) disabled.")
        return

    logger.info("Collector B (Direct ATS) started.")
    while True:
        try:
            companies = _load_companies()
            max_days = settings.ats_max_age_days
            async with httpx.AsyncClient(timeout=15.0) as client:
                tasks = []
                for slug in companies.get("greenhouse", []):
                    tasks.append(_fetch_greenhouse(client, slug, max_days))
                for slug in companies.get("lever", []):
                    tasks.append(_fetch_lever(client, slug, max_days))
                for slug in companies.get("ashby", []):
                    tasks.append(_fetch_ashby(client, slug, max_days))
                for cid in companies.get("smartrecruiters", []):
                    tasks.append(_fetch_smartrecruiters(client, cid, max_days))
                for wd in companies.get("workday", []):
                    tasks.append(_fetch_workday(client, wd, max_days))

                results = await asyncio.gather(*tasks, return_exceptions=True)
                total = 0
                for res in results:
                    if isinstance(res, list):
                        for item in res:
                            await queue.put(item)
                            total += 1
                logger.info("ATS collector cycle complete -> %d candidate jobs", total)
        except Exception as exc:
            logger.error("Collector B (ATS) error: %s", exc)

        await asyncio.sleep(settings.ats_poll_interval_minutes * 60)
