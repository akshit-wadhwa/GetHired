from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import DeviceToken, utcnow
from app.schemas import DeviceTokenIn
from app.security import verify_api_token

router = APIRouter(
    prefix="/api/v1/devices",
    tags=["devices"],
    dependencies=[Depends(verify_api_token)],
)


@router.post("/register")
async def register_device(payload: DeviceTokenIn, db: AsyncSession = Depends(get_db)):
    existing = (
        await db.execute(select(DeviceToken).where(DeviceToken.token == payload.token))
    ).scalar_one_or_none()

    if existing:
        existing.is_active = True
        existing.platform = payload.platform
        existing.device_name = payload.device_name or existing.device_name
        existing.last_seen_at = utcnow()
        token_id = existing.id
    else:
        device = DeviceToken(
            token=payload.token,
            platform=payload.platform,
            device_name=payload.device_name,
            is_active=True,
        )
        db.add(device)
        await db.flush()
        token_id = device.id

    await db.commit()
    return {"ok": True, "id": token_id}
