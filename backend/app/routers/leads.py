from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db import get_db
from app.models.lead import Lead, PipelineState
from app.services.discovery import discover_leads
from app.services.filter import run_cheap_filter
from app.services.research import run_deep_research
from app.services.qualification import run_qualification

router = APIRouter(prefix="/api/leads", tags=["leads"])

@router.post("/discover")
async def trigger_discovery(background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    """Triggers the discovery service to find new leads."""
    new_leads = await discover_leads(db)
    
    # Immediately trigger cheap filter for newly discovered leads in the background
    for lead in new_leads:
        background_tasks.add_task(run_cheap_filter, lead, db)
        
    return {"status": "success", "discovered_count": len(new_leads)}


@router.post("/{lead_id}/filter")
async def trigger_filter(lead_id: str, db: AsyncSession = Depends(get_db)):
    """Manually triggers the cheap filter for a specific lead."""
    lead = (await db.execute(select(Lead).where(Lead.id == lead_id))).scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
        
    updated_lead = await run_cheap_filter(lead, db)
    return {"status": "success", "pipeline_state": updated_lead.pipeline_state}


@router.post("/batch_research")
async def batch_research(background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    """Triggers deep research and qualification for all 'potential' leads."""
    result = await db.execute(select(Lead).where(Lead.pipeline_state == PipelineState.POTENTIAL))
    potential_leads = result.scalars().all()
    
    async def process_lead(lead_id: str):
        # We need a fresh session for the background task to avoid concurrency issues
        from app.db import async_session
        async with async_session() as session:
            db_lead = (await session.execute(select(Lead).where(Lead.id == lead_id))).scalar_one_or_none()
            if db_lead:
                researched_lead = await run_deep_research(db_lead, session)
                await run_qualification(researched_lead, session)

    for lead in potential_leads:
        background_tasks.add_task(process_lead, str(lead.id))
        
    return {"status": "success", "processing_count": len(potential_leads)}


from app.services.matching import match_service
from app.services.contacts import identify_contacts
from app.services.outreach import generate_and_send_outreach
from app.services.responses import classify_and_handle_reply
from pydantic import BaseModel

class MockReplyRequest(BaseModel):
    email_body: str
    contact_email: str

@router.post("/batch_outreach")
async def batch_outreach(background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    """Triggers outreach generation and sending for all 'qualified' leads."""
    result = await db.execute(select(Lead).where(Lead.pipeline_state == PipelineState.QUALIFIED))
    qualified_leads = result.scalars().all()
    
    async def process_lead(lead_id: str):
        from app.db import async_session
        async with async_session() as session:
            db_lead = (await session.execute(select(Lead).where(Lead.id == lead_id))).scalar_one_or_none()
            if db_lead:
                await generate_and_send_outreach(db_lead, session)

    for lead in qualified_leads:
        background_tasks.add_task(process_lead, str(lead.id))
        
    return {"status": "success", "processing_count": len(qualified_leads)}


@router.post("/{lead_id}/mock_reply")
async def mock_reply(lead_id: str, request: MockReplyRequest, db: AsyncSession = Depends(get_db)):
    """Simulates an inbound reply for testing the classifier."""
    lead = (await db.execute(select(Lead).where(Lead.id == lead_id))).scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
        
    updated_lead = await classify_and_handle_reply(lead, request.email_body, request.contact_email, db)
    return {"status": "success", "pipeline_state": updated_lead.pipeline_state}


@router.post("/{lead_id}/meeting_booked")
async def meeting_booked(lead_id: str, db: AsyncSession = Depends(get_db)):
    """
    Calendly webhook simulator. Call this when a prospect clicks the booking link
    and confirms a meeting slot. Transitions the lead to meeting_scheduled and
    dispatches a WhatsApp alert to the SDR.
    """
    from app.services.notifications import notify_sdr
    lead = (await db.execute(select(Lead).where(Lead.id == lead_id))).scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    lead.pipeline_state = PipelineState.MEETING_SCHEDULED

    # Get a top fact for the SDR briefing
    top_fact = ""
    if lead.research_data and lead.research_data.get("facts"):
        top_fact = lead.research_data["facts"][0].get("claim", "")

    # Get contact name for the alert
    contact_name = lead.contacts[0].get("name", "Unknown") if lead.contacts else "Unknown"
    contact_role = lead.contacts[0].get("role", "Unknown") if lead.contacts else "Unknown"

    event = LeadEvent(
        lead_id=lead.id,
        event_type="meeting_booked",
        data={"contact_name": contact_name}
    )
    db.add(event)
    await db.commit()
    await db.refresh(lead)

    await notify_sdr(
        company_name=lead.company_name,
        event_type="meeting_booked",
        context={
            "matched_service": lead.matched_service,
            "contact_name": contact_name,
            "contact_role": contact_role,
            "top_fact": top_fact
        }
    )

    return {"status": "success", "pipeline_state": lead.pipeline_state}




@router.post("/batch_match_contacts")
async def batch_match_contacts(background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    """Triggers service matching and contact enrichment for all 'qualified' leads."""
    result = await db.execute(select(Lead).where(Lead.pipeline_state == PipelineState.QUALIFIED))
    qualified_leads = result.scalars().all()
    
    async def process_lead(lead_id: str):
        from app.db import async_session
        async with async_session() as session:
            db_lead = (await session.execute(select(Lead).where(Lead.id == lead_id))).scalar_one_or_none()
            if db_lead:
                matched_lead = await match_service(db_lead, session)
                await identify_contacts(matched_lead, session)

    for lead in qualified_leads:
        background_tasks.add_task(process_lead, str(lead.id))
        
    return {"status": "success", "processing_count": len(qualified_leads)}


@router.get("/")
async def get_all_leads(db: AsyncSession = Depends(get_db)):
    """Retrieves all leads for the pipeline board."""
    result = await db.execute(select(Lead).order_by(Lead.created_at.desc()))
    leads = result.scalars().all()
    
    # Format for frontend
    formatted = []
    for l in leads:
        formatted.append({
            "id": str(l.id),
            "company_name": l.company_name,
            "company_url": l.company_url,
            "pipeline_state": l.pipeline_state,
            "is_active": l.is_active,
            "created_at": l.created_at.isoformat()
        })
    return {"data": formatted}
