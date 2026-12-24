import asyncio
import logging
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import List

import feedparser
import httpx

from pipeline.models import RawOpportunity

logger = logging.getLogger(__name__)


async def _fetch_unstop(client: httpx.AsyncClient, opp_type: str) -> List[RawOpportunity]:
    """Fetch live Indian internships/jobs from Unstop public API."""
    url = f"https://unstop.com/api/public/opportunity/search-result?opportunity={opp_type}&per_page=30&page=1"
    resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
    if resp.status_code != 200:
        return []
    data = resp.json().get("data", {}).get("data", [])
    out: List[RawOpportunity] = []
    for item in data:
        title = (item.get("title") or "").strip()
        org = (item.get("organisation") or {}).get("name") or "Unstop Company"
        seo_url = item.get("seo_url") or ""
        apply_url = f"https://unstop.com/{seo_url}" if seo_url and not seo_url.startswith("http") else seo_url
        reg_end = item.get("regnRequirements", {}).get("end_regn_dt") or ""
        loc = ", ".join(filter(None, [item.get("city"), item.get("state")])) or "India"
        is_rem = str(item.get("region") or "").lower() == "online" or "remote" in loc.lower()
        if not title:
            continue
        out.append(
            RawOpportunity(
                title=title,
                company_name=org,
                description=f"{title} at {org}. Location: {loc}. Registration ends: {reg_end}.",
                location="Remote" if is_rem else loc,
                is_remote=is_rem,
                apply_url=apply_url or None,
                source_url=apply_url or None,
                primary_source="Unstop",
                category_hint="INTERNSHIP" if opp_type == "internships" else "JOB",
            )
        )
    return out


async def _fetch_himalayas(client: httpx.AsyncClient) -> List[RawOpportunity]:
    """Fetch recent remote tech jobs from Himalayas public API."""
    url = "https://himalayas.app/jobs/api?limit=50"
    resp = await client.get(url)
    if resp.status_code != 200:
        return []
    jobs = resp.json().get("jobs", [])
    out: List[RawOpportunity] = []
    cutoff = datetime.now(timezone.utc) - timedelta(days=5)
    for j in jobs:
        pub_ts = j.get("pubDate")
        if pub_ts:
            try:
                dt = datetime.fromtimestamp(int(pub_ts), tz=timezone.utc)
                if dt < cutoff:
                    continue
            except Exception:
                pass
        locs = j.get("locationRestrictions") or []
        if locs and not any("india" in str(x).lower() or "worldwide" in str(x).lower() for x in locs):
            continue
        min_sal = j.get("minSalary")
        max_sal = j.get("maxSalary")
        curr = j.get("currency") or "USD"
        stipend = f"{curr} {min_sal:,}-{max_sal:,}" if min_sal and max_sal else None
        out.append(
            RawOpportunity(
                title=j.get("title", ""),
                company_name=j.get("companyName", "Remote Co"),
                description=(j.get("description") or j.get("excerpt") or "")[:3500],
                location="Remote",
                is_remote=True,
                apply_url=j.get("applicationLink") or j.get("guid"),
                source_url=j.get("guid"),
                primary_source="Himalayas",
                stipend_or_salary=stipend,
            )
        )
    return out


async def _fetch_remoteok(client: httpx.AsyncClient) -> List[RawOpportunity]:
    """Fetch recent remote software jobs from RemoteOK public API."""
    url = "https://remoteok.com/api"
    resp = await client.get(url, headers={"User-Agent": "GetHired/1.0"})
    if resp.status_code != 200:
        return []
    rows = resp.json()
    out: List[RawOpportunity] = []
    cutoff = datetime.now(timezone.utc) - timedelta(days=5)
    for j in rows[1:60]:
        if not isinstance(j, dict):
            continue
        epoch = j.get("epoch")
        if epoch:
            try:
                if datetime.fromtimestamp(int(epoch), tz=timezone.utc) < cutoff:
                    continue
            except Exception:
                pass
        tags = " ".join(j.get("tags") or [])
        out.append(
            RawOpportunity(
                title=j.get("position", ""),
                company_name=j.get("company", "Remote Co"),
                description=f"{j.get('description', '')[:3000]}\nTags: {tags}",
                location=j.get("location") or "Remote",
                is_remote=True,
                apply_url=j.get("apply_url") or j.get("url"),
                source_url=j.get("url"),
                primary_source="RemoteOK",
            )
        )
    return out


def _fetch_wwr_rss_sync() -> List[RawOpportunity]:
    """Fetch recent remote programming jobs from WeWorkRemotely & Python.org RSS."""
    feeds = [
        ("WeWorkRemotely", "https://weworkremotely.com/categories/remote-programming-jobs.rss"),
        ("WeWorkRemotely", "https://weworkremotely.com/categories/remote-full-stack-programming-jobs.rss"),
        ("WeWorkRemotely", "https://weworkremotely.com/categories/remote-back-end-programming-jobs.rss"),
        ("Python.org", "https://www.python.org/jobs/feed/rss/"),
        ("OffCampusJobs4u", "https://offcampusjobs4u.com/feed/"),
        ("FreshersNow", "https://www.freshersnow.com/feed/"),
    ]
    out: List[RawOpportunity] = []
    cutoff = datetime.now(timezone.utc) - timedelta(days=5)
    for src_name, feed_url in feeds:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:25]:
                pub = entry.get("published", "")
                if pub:
                    try:
                        dt = parsedate_to_datetime(pub)
                        if dt.tzinfo is None:
                            dt = dt.replace(tzinfo=timezone.utc)
                        if dt < cutoff:
                            continue
                    except Exception:
                        pass
                raw_title = (entry.get("title") or "").strip()
                if ":" in raw_title:
                    company, title = [x.strip() for x in raw_title.split(":", 1)]
                else:
                    company, title = src_name, raw_title
                link = entry.get("link") or ""
                out.append(
                    RawOpportunity(
                        title=title,
                        company_name=company,
                        description=(entry.get("summary") or "")[:3000],
                        location="Remote",
                        is_remote=True,
                        apply_url=link,
                        source_url=link,
                        primary_source=src_name,
                    )
                )
        except Exception as exc:
            logger.debug("RSS error (%s): %s", src_name, exc)
    return out


async def _fetch_jobicy(client: httpx.AsyncClient) -> List[RawOpportunity]:
    """Fetch recent remote dev jobs from Jobicy public API."""
    url = "https://jobicy.com/api/v2/remote-jobs?count=50&tag=dev"
    resp = await client.get(url, headers={"User-Agent": "GetHired/1.0"})
    if resp.status_code != 200:
        return []
    jobs = resp.json().get("jobs", [])
    out: List[RawOpportunity] = []
    cutoff = datetime.now(timezone.utc) - timedelta(days=5)
    for j in jobs:
        pub = j.get("pubDate")
        if pub:
            try:
                dt = datetime.fromisoformat(str(pub).replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                if dt < cutoff:
                    continue
            except Exception:
                pass
        geo = (j.get("jobGeo") or "").lower()
        if geo and not any(k in geo for k in ("anywhere", "worldwide", "india", "apac", "asia")):
            continue
        out.append(
            RawOpportunity(
                title=j.get("jobTitle", ""),
                company_name=j.get("companyName", "Remote Co"),
                description=(j.get("jobDescription") or j.get("jobExcerpt") or "")[:3500],
                location="Remote",
                is_remote=True,
                apply_url=j.get("url"),
                source_url=j.get("url"),
                primary_source="Jobicy",
            )
        )
    return out


async def _fetch_themuse(client: httpx.AsyncClient, level: str) -> List[RawOpportunity]:
    """Fetch Entry Level and Internship software jobs from The Muse public API."""
    url = f"https://www.themuse.com/api/public/jobs?category=Software%20Engineering&level={level}&page=1"
    resp = await client.get(url)
    if resp.status_code != 200:
        return []
    results = resp.json().get("results", [])
    out: List[RawOpportunity] = []
    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    for j in results:
        pub = j.get("publication_date")
        if pub:
            try:
                dt = datetime.fromisoformat(str(pub).replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                if dt < cutoff:
                    continue
            except Exception:
                pass
        locs = [l.get("name", "") for l in (j.get("locations") or [])]
        loc_str = ", ".join(locs)
        is_rem = "remote" in loc_str.lower() or "flexible" in loc_str.lower()
        if loc_str and not (is_rem or "india" in loc_str.lower()):
            continue
        company = (j.get("company") or {}).get("name") or "The Muse"
        landing = (j.get("refs") or {}).get("landing_page")
        out.append(
            RawOpportunity(
                title=j.get("name", ""),
                company_name=company,
                description=(j.get("contents") or "")[:3500],
                location="Remote" if is_rem else (loc_str or "India"),
                is_remote=is_rem,
                apply_url=landing,
                source_url=landing,
                primary_source="The Muse",
                category_hint="INTERNSHIP" if level == "Internship" else "JOB",
            )
        )
    return out


async def _fetch_devitjobs(client: httpx.AsyncClient) -> List[RawOpportunity]:
    """Fetch software jobs from DevITjobs public JSON feed."""
    url = "https://devitjobs.com/api/jobsLight"
    resp = await client.get(url, headers={"User-Agent": "GetHired/1.0"})
    if resp.status_code != 200:
        return []
    jobs = resp.json()
    if not isinstance(jobs, list):
        return []
    out: List[RawOpportunity] = []
    for j in jobs[:60]:
        exp = str(j.get("expLevel") or "").lower()
        if exp and exp not in ("junior", "intern", "regular", ""):
            continue
        is_rem = bool(j.get("remoteOnly")) or "remote" in str(j.get("workplace", "")).lower()
        city = j.get("actualCity") or "Remote"
        if not (is_rem or "india" in str(city).lower()):
            continue
        slug = j.get("jobUrl") or ""
        apply_url = f"https://devitjobs.com/jobs/{slug}" if slug else None
        out.append(
            RawOpportunity(
                title=j.get("name", ""),
                company_name=j.get("company", "DevITjobs"),
                description=f"{j.get('name', '')} ({j.get('expLevel', '')}). Tech: {', '.join(j.get('technologies') or [])}",
                location="Remote" if is_rem else city,
                is_remote=is_rem,
                apply_url=apply_url,
                source_url=apply_url,
                primary_source="DevITjobs",
            )
        )
    return out


async def _fetch_hn_hiring(client: httpx.AsyncClient) -> List[RawOpportunity]:
    """Fetch recent startup intern/junior hiring comments from Hacker News Algolia API."""
    cutoff_ts = int((datetime.now(timezone.utc) - timedelta(days=7)).timestamp())
    url = (
        "https://hn.algolia.com/api/v1/search_by_date"
        f"?query=intern%20OR%20junior%20OR%20remote&tags=comment&numericFilters=created_at_i>{cutoff_ts}&hitsPerPage=30"
    )
    resp = await client.get(url)
    if resp.status_code != 200:
        return []
    hits = resp.json().get("hits", [])
    out: List[RawOpportunity] = []
    for h in hits:
        text = (h.get("comment_text") or "").strip()
        low = text.lower()
        if not any(k in low for k in ("hiring", "apply", "remote", "intern", "full-time", "software")):
            continue
        story_title = h.get("story_title") or "HN Who is Hiring"
        if "hiring" not in story_title.lower():
            continue
        obj_id = h.get("objectID")
        hn_url = f"https://news.ycombinator.com/item?id={obj_id}" if obj_id else None
        out.append(
            RawOpportunity(
                title=f"Startup Software Role ({h.get('author', 'HN')})",
                company_name=h.get("author") or "HN Startup",
                description=text[:3500],
                location="Remote" if "remote" in low else "India",
                is_remote="remote" in low,
                apply_url=hn_url,
                source_url=hn_url,
                primary_source="HackerNews",
            )
        )
    return out


async def run_portals_collector(queue: asyncio.Queue) -> None:
    logger.info("Collector G (Multi-Portal: Unstop, Himalayas, RemoteOK, WWR, Jobicy, The Muse, HN) started.")
    while True:
        try:
            wwr_items = await asyncio.to_thread(_fetch_wwr_rss_sync)
            for item in wwr_items:
                await queue.put(item)

            async with httpx.AsyncClient(timeout=15.0) as client:
                results = await asyncio.gather(
                    _fetch_unstop(client, "internships"),
                    _fetch_unstop(client, "jobs"),
                    _fetch_himalayas(client),
                    _fetch_remoteok(client),
                    _fetch_jobicy(client),
                    _fetch_themuse(client, "Internship"),
                    _fetch_themuse(client, "Entry%20Level"),
                    _fetch_devitjobs(client),
                    _fetch_hn_hiring(client),
                    return_exceptions=True,
                )
                total = len(wwr_items)
                for res in results:
                    if isinstance(res, list):
                        for item in res:
                            await queue.put(item)
                            total += 1
            logger.info("Multi-Portal collector cycle complete -> %d candidate jobs", total)
        except Exception as exc:
            logger.error("Collector G (Portals) error: %s", exc)

        await asyncio.sleep(3 * 60)
