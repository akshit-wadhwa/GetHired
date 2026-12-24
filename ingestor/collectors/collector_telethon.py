import asyncio
import logging
import re
from typing import Optional

from config import get_settings
from pipeline.models import RawOpportunity

logger = logging.getLogger(__name__)

URL_REGEX = re.compile(r"https?://[^\s\)\]>\"']+")


def _extract_company_and_title(text: str) -> tuple[str, str]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    first_line = lines[0][:140] if lines else "Telegram Off-Campus Alert"
    company_match = re.search(r"(?:company|org|organization)\s*[:\-]\s*([^\n]+)", text, re.IGNORECASE)
    if company_match:
        return first_line, company_match.group(1).strip()[:100]
    if " at " in first_line:
        parts = first_line.split(" at ", 1)
        return parts[0].strip(), parts[1].strip()[:100]
    return first_line, "Off-Campus / Telegram"


async def run_telethon_collector(queue: asyncio.Queue) -> None:
    settings = get_settings()
    if not settings.telethon_enabled:
        logger.info("Collector C (Telethon) disabled.")
        return

    if not settings.telegram_api_id or not settings.telegram_api_hash:
        logger.warning("Collector C (Telethon) enabled but TELEGRAM_API_ID/HASH missing.")
        return

    try:
        from telethon import TelegramClient, events
    except ImportError:
        logger.error("telethon package not installed.")
        return

    channels = settings.channel_list
    if not channels:
        logger.warning("No TELEGRAM_CHANNELS configured.")
        return

    client = TelegramClient(
        settings.telegram_session_name,
        int(settings.telegram_api_id),
        settings.telegram_api_hash,
    )

    @client.on(events.NewMessage(chats=channels))
    async def handler(event):
        try:
            text = event.raw_text or ""
            if len(text) < 20:
                return
            urls = URL_REGEX.findall(text)
            apply_url: Optional[str] = urls[0] if urls else None
            title, company = _extract_company_and_title(text)

            await queue.put(
                RawOpportunity(
                    title=title,
                    company_name=company,
                    description=text,
                    location="India",
                    is_remote="remote" in text.lower(),
                    apply_url=apply_url,
                    source_url=apply_url,
                    primary_source="Telegram",
                )
            )
            logger.info("Telethon captured real-time post: %s", title)
        except Exception as exc:
            logger.warning("Telethon message handler error: %s", exc)

    try:
        await client.start()
        logger.info("Collector C (Telethon) listening on %s", channels)
        await client.run_until_disconnected()
    except Exception as exc:
        logger.error("Collector C (Telethon) crashed: %s", exc)
