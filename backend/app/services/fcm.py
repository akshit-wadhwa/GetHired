import logging
import os
from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import DeviceToken, Opportunity

logger = logging.getLogger(__name__)
_firebase_initialized = False
_firebase_available = False


def _init_firebase() -> bool:
    global _firebase_initialized, _firebase_available
    if _firebase_initialized:
        return _firebase_available

    _firebase_initialized = True
    settings = get_settings()
    cred_path = settings.firebase_credentials_path

    if not cred_path or not os.path.exists(cred_path):
        logger.info("Firebase credentials not found at %s; FCM push disabled.", cred_path)
        _firebase_available = False
        return False

    try:
        import firebase_admin
        from firebase_admin import credentials

        if not firebase_admin._apps:
            cred = credentials.Certificate(cred_path)
            firebase_admin.initialize_app(cred)
        _firebase_available = True
        logger.info("Firebase Admin SDK initialized successfully.")
    except Exception as exc:
        logger.warning("Failed to initialize Firebase Admin SDK: %s", exc)
        _firebase_available = False

    return _firebase_available


async def send_opportunity_push(db: AsyncSession, opp: Opportunity) -> int:
    """Send high-priority FCM push notification to all active Android/Web devices."""
    if not _init_firebase():
        return 0

    result = await db.execute(select(DeviceToken).where(DeviceToken.is_active.is_(True)))
    tokens: List[str] = [row.token for row in result.scalars().all()]
    if not tokens:
        return 0

    try:
        from firebase_admin import messaging

        badge_text = {
            "ELIGIBLE": "FINAL YEAR ELIGIBLE",
            "UNCLEAR": "CHECK JD",
            "NOT_ELIGIBLE": "GRADUATED ONLY",
        }.get(opp.final_year_status, opp.final_year_status)

        loc = "Remote" if opp.location_type == "REMOTE" else (opp.city_state or opp.location_type)
        title = f"[{badge_text}] {opp.company_name}"
        body = f"{opp.title} • {loc} • via {opp.primary_source}"

        msg = messaging.MulticastMessage(
            tokens=tokens,
            notification=messaging.Notification(title=title, body=body),
            data={
                "opportunity_id": opp.id,
                "category": opp.category,
                "final_year_status": opp.final_year_status,
                "direct_apply_url": opp.direct_apply_url or "",
                "deep_link": f"GetHired://opportunity/{opp.id}",
            },
            android=messaging.AndroidConfig(
                priority="high",
                notification=messaging.AndroidNotification(
                    channel_id="gethired_alerts",
                    click_action="FLUTTER_NOTIFICATION_CLICK",
                ),
            ),
        )
        response = messaging.send_each_for_multicast(msg)
        logger.info("FCM sent: success=%d failure=%d", response.success_count, response.failure_count)
        return response.success_count
    except Exception as exc:
        logger.warning("FCM broadcast error: %s", exc)
        return 0
