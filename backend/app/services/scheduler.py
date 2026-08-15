"""APScheduler background tasks for follow-ups."""

import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db import async_session
from app.models.lead import Lead, PipelineState
from app.models.outreach import OutreachEmail
from app.services.outreach import generate_and_send_outreach

logger = logging.getLogger("salespilot.services.scheduler")

scheduler = AsyncIOScheduler()

async def check_follow_ups():
    """Finds leads in CONTACTED state needing a follow-up."""
    logger.info("Running scheduled follow-up check...")
    
    async with async_session() as db:
        # Find leads in CONTACTED state
        result = await db.execute(select(Lead).where(Lead.pipeline_state == PipelineState.CONTACTED).options(selectinload(Lead.events)))
        contacted_leads = result.scalars().all()
        
        for lead in contacted_leads:
            # Check if there's any inbound reply
            inbound_check = await db.execute(
                select(OutreachEmail)
                .where(OutreachEmail.lead_id == lead.id)
                .where(OutreachEmail.is_inbound == True)
            )
            has_replied = inbound_check.first() is not None
            
            if has_replied:
                continue
                
            # Check when the last email was sent
            outbound_check = await db.execute(
                select(OutreachEmail)
                .where(OutreachEmail.lead_id == lead.id)
                .where(OutreachEmail.is_inbound == False)
                .order_by(OutreachEmail.sent_at.desc())
                .limit(1)
            )
            last_email = outbound_check.scalar_one_or_none()
            
            if not last_email:
                continue
                
            # If > 3 days (or > 1 min for demo)
            time_diff = datetime.utcnow().replace(tzinfo=None) - last_email.sent_at.replace(tzinfo=None)
            
            # Use 60 seconds for demo purposes so it can be seen in a hackathon
            if time_diff.total_seconds() > 60:
                logger.info(f"Triggering follow-up for {lead.company_name}")
                await generate_and_send_outreach(lead, db, is_followup=True)


def start_scheduler():
    """Starts the APScheduler."""
    # Run every 30 seconds for the hackathon demo
    scheduler.add_job(check_follow_ups, 'interval', seconds=30)
    scheduler.start()
    logger.info("Follow-up scheduler started.")
