"""Decision-maker identification service."""

import logging
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from langchain_openai import ChatOpenAI

from app.config import settings
from app.models.lead import Lead, LeadEvent, PipelineState
from app.adapters.enrichment import get_enrichment_adapter

logger = logging.getLogger("salespilot.services.contacts")

class RoleDeduction(BaseModel):
    target_roles: list[str] = Field(
        description="List of 2-3 specific C-level or VP-level job titles most likely to buy the matched service. (e.g. ['CTO', 'VP of Engineering'])"
    )

async def identify_contacts(lead: Lead, db: AsyncSession) -> Lead:
    """Deduces target roles and uses enrichment adapter to find real people."""
    if not lead.matched_service:
        logger.warning(f"Lead {lead.id} has no matched service. Cannot identify contacts.")
        return lead
        
    logger.info(f"Identifying decision makers for {lead.company_name}")
    
    # 1. Deduce target roles using LLM
    if settings.is_demo_mode:
        roles = ["CTO", "VP of Sales"]
    else:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=settings.openai_api_key)
        structured_llm = llm.with_structured_output(RoleDeduction)
        
        prompt = (
            f"We are selling the following service: '{lead.matched_service}'.\n"
            f"The target company is {lead.company_name}.\n"
            f"Based on standard B2B buying committees, which 2-3 executive job titles are the most relevant decision makers for this service?\n"
            f"Return only the job titles."
        )
        result = await structured_llm.ainvoke(prompt)
        roles = result.target_roles

    # 2. Enrich contacts using adapter
    enrichment_adapter = get_enrichment_adapter()
    contacts = await enrichment_adapter.find_contacts(lead.company_name, roles)
    
    lead.contacts = contacts
    
    # State doesn't strictly change here based on Checkpoint requirements, but it's now fully prepared for Outreach
    event = LeadEvent(
        lead_id=lead.id,
        event_type="contacts_identified",
        data={"target_roles": roles, "found_contacts": len(contacts)}
    )
    db.add(event)
    await db.commit()
    await db.refresh(lead)
    
    logger.info(f"Identified {len(contacts)} decision makers for {lead.company_name}")
    return lead
