import asyncio
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import List

import httpx
from bs4 import BeautifulSoup

from pipeline.models import RawOpportunity

logger = logging.getLogger(__name__)

# Public Indian fresher, off-campus, internship & walk-in Telegram channels (no OTP/API keys required via t.me/s/)
PUBLIC_TELEGRAM_CHANNELS = [
    "offcampusjobs4u",
    "fresherjobsindia",
    "offcampus_phodenge",
    "internship_updates_india",
    "walkin_drives_india",
    "jobs_and_internships_updates",
    "fresherscamp",
    "goyalarsh",
    "krishan_kumar_jobs",
    "techjobs_india",
]


def _extract_title_company(text: str) -> tuple[str, str]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    title = lines[0][:150] if lines else "Telegram Job Alert"
    m_comp = re.search(r"(?:company|org|organization)\s*[:\-]\s*([^\n]+)", text, re.IGNORECASE)
    company = m_comp.group(1).strip()[:100] if m_comp else "Telegram Channel"
    return title, company


async def _fetch_channel_web(client: httpx.AsyncClient, channel: str) -> List[RawOpportunity]:
    url = f"https://t.me/s/{channel}"
    resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
    if resp.status_code != 200:
        return []
    soup = BeautifulSoup(resp.text, "lxml")
    messages = soup.select("div.tgme_widget_message_wrap")
    cutoff = datetime.now(timezone.utc) - timedelta(days=3)
    out: List[RawOpportunity] = []

    for wrap in messages[-15:]:
        time_el = wrap.select_one("time[datetime]")
        if time_el and time_el.get("datetime"):
            try:
                dt = datetime.fromisoformat(time_el["datetime"].replace("Z", "+00:00"))
                if dt < cutoff:
                    continue
            except Exception:
                pass

        text_el = wrap.select_one("div.tgme_widget_message_text")
        if not text_el:
            continue
        text = text_el.get_text(separator="\n", strip=True)
        if len(text) < 25:
            continue

        apply_url = None
        for a in text_el.select("a[href]"):
            href = a["href"]
            if href.startswith("http") and "t.me/" not in href:
                apply_url = href
                break

        msg_link_el = wrap.select_one("a.tgme_widget_message_date[href]")
        src_url = msg_link_el["href"] if msg_link_el else url
        title, company = _extract_title_company(text)

        out.append(
            RawOpportunity(
                title=title,
                company_name=company,
                description=text[:3500],
                location="Remote" if "remote" in text.lower() else "India",
                is_remote="remote" in text.lower(),
                apply_url=apply_url or src_url,
                source_url=src_url,
                primary_source="Telegram",
            )
        )
    return out


async def run_telegram_web_collector(queue: asyncio.Queue) -> None:
    logger.info("Collector C2 (Public Telegram Web Channels) started.")
    while True:
        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                tasks = [_fetch_channel_web(client, ch) for ch in PUBLIC_TELEGRAM_CHANNELS]
                results = await asyncio.gather(*tasks, return_exceptions=True)
                total = 0
                for res in results:
                    if isinstance(res, list):
                        for item in res:
                            await queue.put(item)
                            total += 1
            logger.info("Public Telegram Web cycle complete -> %d candidate posts", total)
        except Exception as exc:
            logger.error("Collector C2 (Telegram Web) error: %s", exc)

        await asyncio.sleep(2 * 60)
