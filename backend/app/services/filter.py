"""Cheap filter service to discard obvious mismatches."""

import logging
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from langchain_openai import ChatOpenAI

from app.config import settings
from app.models.icp import ICPProfile
from app.models.lead import Lead, LeadEvent, PipelineState

logger = logging.getLogger("salespilot.services.filter")

class FilterDecision(BaseModel):
    is_match: bool = Field(description="True if the company might fit the ICP, False if it is an obvious mismatch.")
    reasoning: str = Field(description="Short explanation of why it passed or failed.")

async def run_cheap_filter(lead: Lead, db: AsyncSession) -> Lead:
    """Evaluates a discovered lead against the ICP using a cheap LLM call."""
    if lead.pipeline_state != PipelineState.DISCOVERED:
        return lead
        
    icp = (await db.execute(select(ICPProfile).where(ICPProfile.version == lead.icp_version))).scalar_one_or_none()
    if not icp:
        logger.error(f"ICP version {lead.icp_version} not found for lead {lead.id}")
        return lead

    snippet = lead.discovery_data.get("content", "")
    title = lead.discovery_data.get("title", "")

    if settings.is_demo_mode:
        # Simple rule-based mock filter for demo
        text = (title + " " + snippet).lower()
        is_match = "b2b" in text or "saas" in text or "software" in text or "agency" in text
        reasoning = "Mock filter: Keyword match found." if is_match else "Mock filter: No B2B/SaaS keywords found."
        decision = FilterDecision(is_match=is_match, reasoning=reasoning)
    else:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=settings.openai_api_key)
        structured_llm = llm.with_structured_output(FilterDecision)
        
        prompt = (
            f"Evaluate if this company is an OBVIOUS MISMATCH for our Ideal Customer Profile.\n"
            f"If it might be a fit, or if there isn't enough info to reject it, pass it (is_match=True).\n"
            f"Only reject (is_match=False) if it clearly violates the ICP (e.g. B2C when we want B2B, wrong industry).\n\n"
            f"ICP:\n"
            f"- Location: {icp.target_location}\n"
            f"- Industry: {icp.target_industry}\n"
            f"- Size: {icp.company_size_band}\n"
            f"- Special: {icp.special_targeting}\n\n"
            f"Company info (from search snippet):\n"
            f"Name: {title}\n"
            f"Snippet: {snippet}"
        )
        decision = await structured_llm.ainvoke(prompt)

    # Update state
    if decision.is_match:
        lead.pipeline_state = PipelineState.POTENTIAL
        event_type = "cheap_filter_passed"
    else:
        lead.pipeline_state = PipelineState.NOT_QUALIFIED
        lead.is_active = False
        event_type = "cheap_filter_rejected"

    # Log event
    event = LeadEvent(
        lead_id=lead.id,
        event_type=event_type,
        data={"reasoning": decision.reasoning}
    )
    db.add(event)
    await db.commit()
    await db.refresh(lead)
    
    logger.info(f"Cheap filter for {lead.company_name}: {event_type} - {decision.reasoning}")
    return lead
