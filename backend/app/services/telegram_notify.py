import logging
import httpx

from app.config import get_settings
from app.models import Opportunity

logger = logging.getLogger(__name__)


async def send_telegram_fallback(opp: Opportunity) -> bool:
    """Optional Telegram Bot fallback ping when a new MCA-eligible opportunity lands."""
    settings = get_settings()
    if not settings.telegram_bot_token or not settings.telegram_alert_chat_id:
        return False

    badge = {
        "ELIGIBLE": "GREEN - FINAL YEAR ELIGIBLE",
        "UNCLEAR": "AMBER - CHECK JD",
        "NOT_ELIGIBLE": "RED - GRADUATED ONLY",
    }.get(opp.final_year_status, opp.final_year_status)

    skills = ", ".join(opp.matched_skills[:6]) if opp.matched_skills else "General CS/IT"
    apply_link = opp.direct_apply_url or opp.source_url or "N/A"
    loc = "Remote" if opp.location_type == "REMOTE" else (opp.city_state or opp.location_type)

    text = (
        f"*{opp.title}* — {opp.company_name}\n"
        f"Category: `{opp.category}` | Mode: `{loc}`\n"
        f"Eligibility: `{badge}`\n"
        f"Skills: {skills}\n"
        f"Source: {opp.primary_source}\n"
        f"Apply: {apply_link}"
    )

    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                url,
                json={
                    "chat_id": settings.telegram_alert_chat_id,
                    "text": text,
                    "parse_mode": "Markdown",
                    "disable_web_page_preview": True,
                },
            )
            return resp.status_code == 200
    except Exception as exc:
        logger.warning("Telegram fallback ping failed: %s", exc)
        return False
