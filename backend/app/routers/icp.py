from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db import get_db
from app.models.icp import ICPProfile

router = APIRouter(prefix="/api/icp", tags=["icp"])

class ICPCreateSchema(BaseModel):
    target_location: str
    target_industry: str
    company_size_band: str
    special_targeting: str | None = None

@router.post("/")
async def create_icp(icp_data: ICPCreateSchema, db: AsyncSession = Depends(get_db)):
    """Creates a new versioned ICP profile and deactivates old ones."""
    # Deactivate current active
    active_result = await db.execute(select(ICPProfile).where(ICPProfile.is_active == True))
    active_icps = active_result.scalars().all()
    
    current_version = 0
    for old_icp in active_icps:
        old_icp.is_active = False
        if old_icp.version > current_version:
            current_version = old_icp.version

    # Insert new
    new_icp = ICPProfile(
        version=current_version + 1,
        target_location=icp_data.target_location,
        target_industry=icp_data.target_industry,
        company_size_band=icp_data.company_size_band,
        special_targeting=icp_data.special_targeting,
        is_active=True
    )
    db.add(new_icp)
    await db.commit()
    await db.refresh(new_icp)

    return {"status": "success", "data": new_icp}


@router.get("/latest")
async def get_latest_icp(db: AsyncSession = Depends(get_db)):
    """Retrieves the currently active ICP."""
    result = await db.execute(select(ICPProfile).where(ICPProfile.is_active == True).limit(1))
    active_icp = result.scalar_one_or_none()
    
    return {"data": active_icp}
