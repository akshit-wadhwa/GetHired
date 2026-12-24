from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import IngestionLog, Opportunity, Source
from app.security import verify_api_token
from app.services.websocket_manager import ws_manager

router = APIRouter(prefix="/api/v1/health", tags=["health"])


@router.get("")
async def health_check():
    return {"status": "ok"}


@router.get("/details", dependencies=[Depends(verify_api_token)])
async def health_details(db: AsyncSession = Depends(get_db)):
    total_opps = (await db.execute(select(func.count(Opportunity.id)))).scalar() or 0
    sources = (await db.execute(select(Source))).scalars().all()
    recent_logs = (
        await db.execute(
            select(IngestionLog).order_by(IngestionLog.created_at.desc()).limit(10)
        )
    ).scalars().all()

    return {
        "status": "ok",
        "total_opportunities": total_opps,
        "ws_clients": len(ws_manager.active_connections),
        "sources": [
            {
                "name": s.name,
                "is_active": s.is_active,
                "total_ingested": s.total_ingested,
                "last_run_at": s.last_run_at,
            }
            for s in sources
        ],
        "recent_logs": [
            {
                "source_name": log.source_name,
                "status": log.status,
                "stage2_eligible": log.stage2_eligible,
                "merged_count": log.merged_count,
                "created_at": log.created_at,
            }
            for log in recent_logs
        ],
    }
