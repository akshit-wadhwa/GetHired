import asyncio
import email
import imaplib
import logging
from email.header import decode_header
from typing import List

from bs4 import BeautifulSoup

from config import get_settings
from pipeline.models import RawOpportunity

logger = logging.getLogger(__name__)

ALERT_SOURCES = {
    "naukri": "Naukri Email",
    "linkedin": "LinkedIn Email",
    "indeed": "Indeed Email",
    "foundit": "Foundit Email",
    "internshala": "Internshala Email",
    "unstop": "Unstop Email",
    "cutshort": "Cutshort Email",
    "googlealerts": "Google Alerts",
}


def _decode_mime_words(s: str) -> str:
    parts = decode_header(s or "")
    out = []
    for part, enc in parts:
        if isinstance(part, bytes):
            out.append(part.decode(enc or "utf-8", errors="ignore"))
        else:
            out.append(part)
    return "".join(out)


def _detect_source(sender: str, subject: str) -> str:
    combined = f"{sender} {subject}".lower()
    for key, label in ALERT_SOURCES.items():
        if key in combined:
            return label
    return "Email Alert"


def _poll_imap_sync(host: str, port: int, user: str, password: str) -> List[RawOpportunity]:
    items: List[RawOpportunity] = []
    mail = imaplib.IMAP4_SSL(host, port)
    try:
        mail.login(user, password)
        mail.select("INBOX")
        status, messages = mail.search(None, "UNSEEN")
        if status != "OK" or not messages[0]:
            return items

        for num in messages[0].split()[:25]:
            _, msg_data = mail.fetch(num, "(RFC822)")
            for response_part in msg_data:
                if not isinstance(response_part, tuple):
                    continue
                msg = email.message_from_bytes(response_part[1])
                subject = _decode_mime_words(msg.get("Subject", ""))
                sender = _decode_mime_words(msg.get("From", ""))
                source_label = _detect_source(sender, subject)

                body_html = ""
                body_text = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        ctype = part.get_content_type()
                        payload = part.get_payload(decode=True)
                        if not payload:
                            continue
                        text = payload.decode("utf-8", errors="ignore")
                        if ctype == "text/html":
                            body_html += text
                        elif ctype == "text/plain":
                            body_text += text
                else:
                    payload = msg.get_payload(decode=True)
                    if payload:
                        body_html = payload.decode("utf-8", errors="ignore")

                links = []
                clean_text = body_text
                if body_html:
                    soup = BeautifulSoup(body_html, "lxml")
                    clean_text = soup.get_text(separator="\n", strip=True)
                    for a in soup.find_all("a", href=True):
                        href = a["href"]
                        if href.startswith("http") and "unsubscribe" not in href.lower():
                            links.append((a.get_text(strip=True), href))

                if links:
                    for link_text, href in links[:5]:
                        title = link_text if len(link_text) > 5 else subject
                        items.append(
                            RawOpportunity(
                                title=title[:250],
                                company_name=source_label,
                                description=clean_text[:3000],
                                location="India",
                                is_remote="remote" in clean_text.lower(),
                                apply_url=href,
                                source_url=href,
                                primary_source=source_label,
                            )
                        )
                else:
                    items.append(
                        RawOpportunity(
                            title=subject[:250] or "Job Alert",
                            company_name=source_label,
                            description=clean_text[:3000],
                            location="India",
                            is_remote="remote" in clean_text.lower(),
                            primary_source=source_label,
                        )
                    )
    finally:
        try:
            mail.logout()
        except Exception:
            pass
    return items


async def run_imap_collector(queue: asyncio.Queue) -> None:
    settings = get_settings()
    if not settings.imap_enabled:
        logger.info("Collector D (IMAP) disabled.")
        return

    if not settings.imap_user or not settings.imap_app_password:
        logger.warning("Collector D (IMAP) enabled but credentials missing.")
        return

    logger.info("Collector D (IMAP) started for %s", settings.imap_user)
    while True:
        try:
            batch = await asyncio.to_thread(
                _poll_imap_sync,
                settings.imap_host,
                settings.imap_port,
                settings.imap_user,
                settings.imap_app_password,
            )
            for item in batch:
                await queue.put(item)
            if batch:
                logger.info("IMAP collector parsed %d alert items", len(batch))
        except Exception as exc:
            logger.error("Collector D (IMAP) error: %s", exc)

        await asyncio.sleep(settings.imap_poll_interval_seconds)
