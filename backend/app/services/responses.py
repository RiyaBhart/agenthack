"""Response classification service."""

import logging
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from langchain_openai import ChatOpenAI

from app.config import settings
from app.models.lead import Lead, LeadEvent, PipelineState
from app.models.outreach import OutreachEmail
from app.services.notifications import notify_sdr

logger = logging.getLogger("salespilot.services.responses")

class ResponseClassification(BaseModel):
    category: str = Field(description="Must be one of: Positive/Interested, Meeting requested, Question, Pricing objection, Technical objection, Not interested, Not now, Wrong person/Referral, Other.")
    reasoning: str = Field(description="Why this category was chosen.")

async def classify_and_handle_reply(lead: Lead, email_body: str, contact_email: str, db: AsyncSession):
    """Classifies an inbound reply and updates pipeline state."""
    logger.info(f"Classifying inbound reply from {contact_email} for {lead.company_name}")
    
    if settings.is_demo_mode and not settings.openai_api_key:
        category = "Positive/Interested"
        reasoning = "Mock classifier."
    else:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=settings.openai_api_key)
        structured_llm = llm.with_structured_output(ResponseClassification)
        
        prompt = (
            f"Classify the following inbound email reply from a sales prospect.\n\n"
            f"Reply:\n'{email_body}'\n\n"
            f"Categories: Positive/Interested, Meeting requested, Question, Pricing objection, Technical objection, Not interested, Not now, Wrong person/Referral, Other."
        )
        result = await structured_llm.ainvoke(prompt)
        category = result.category
        reasoning = result.reasoning

    # Save inbound email
    inbound_email = OutreachEmail(
        lead_id=lead.id,
        contact_name="Unknown", # Would typically match from thread
        contact_email=contact_email,
        contact_role="Unknown",
        subject="Re: Outreach",
        body=email_body,
        is_inbound=True,
        classification=category
    )
    db.add(inbound_email)

    # Determine state transition
    old_state = lead.pipeline_state
    if category in ["Positive/Interested", "Question"]:
        lead.pipeline_state = PipelineState.INTERESTED
        # Notify the SDR immediately
        await notify_sdr(
            company_name=lead.company_name,
            event_type="positive_reply",
            context={
                "matched_service": lead.matched_service,
                "reply_snippet": email_body
            }
        )
    elif category == "Meeting requested":
        lead.pipeline_state = PipelineState.MEETING_SCHEDULED
        await notify_sdr(
            company_name=lead.company_name,
            event_type="meeting_requested",
            context={
                "matched_service": lead.matched_service,
                "reply_snippet": email_body
            }
        )
    elif category in ["Not interested", "Not now"]:
        lead.pipeline_state = PipelineState.NOT_INTERESTED
    elif category in ["Pricing objection", "Technical objection", "Wrong person/Referral"]:
        # Remain in contacted for human review
        pass

    event = LeadEvent(
        lead_id=lead.id,
        event_type="reply_received",
        data={"classification": category, "reasoning": reasoning, "old_state": old_state, "new_state": lead.pipeline_state}
    )
    db.add(event)
    await db.commit()
    await db.refresh(lead)
    
    logger.info(f"Reply classified as '{category}'. Lead state updated to {lead.pipeline_state}.")
    return lead
