"""Service matching service."""

import logging
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from langchain_openai import ChatOpenAI

from app.config import settings
from app.models.knowledge import CompanyKnowledgeStructured
from app.models.lead import Lead, LeadEvent, PipelineState

logger = logging.getLogger("salespilot.services.matching")

class MatchResult(BaseModel):
    selected_service: str = Field(description="The exact name of the selected service from the available list.")
    reasoning: str = Field(description="Why this service is the best fit, citing the RAG facts and the lead's business problems.")

async def match_service(lead: Lead, db: AsyncSession) -> Lead:
    """Picks the single best-fit service/product to pitch based on RAG and research."""
    if lead.pipeline_state != PipelineState.QUALIFIED:
        return lead
        
    rag = (await db.execute(select(CompanyKnowledgeStructured).order_by(CompanyKnowledgeStructured.created_at.desc()).limit(1))).scalar_one_or_none()
    
    if not rag or not rag.services:
        logger.error(f"No services available in RAG for matching lead {lead.id}")
        return lead

    business_problems = lead.research_data.get("business_problems", [])
    research_facts = lead.research_data.get("facts", [])
    
    if settings.is_demo_mode:
        selected = rag.services[0]
        reasoning = "Mock matching: Defaulted to the first available service."
        result = MatchResult(selected_service=selected, reasoning=reasoning)
    else:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=settings.openai_api_key)
        structured_llm = llm.with_structured_output(MatchResult)
        
        # Enforce strict selection from available services
        services_list_str = "\n".join([f"- {s}" for s in rag.services])
        
        prompt = (
            f"You are a sales strategist. We need to pitch EXACTLY ONE service to a qualified lead.\n"
            f"You MUST select the service exactly as written from the 'Available Services' list below.\n\n"
            f"--- AVAILABLE SERVICES ---\n"
            f"{services_list_str}\n\n"
            f"--- LEAD RESEARCH ---\n"
            f"Company: {lead.company_name}\n"
            f"Problems: {business_problems}\n"
            f"Facts: {research_facts}\n\n"
            f"Which single service is the best fit? Provide the exact name and your reasoning."
        )
        result = await structured_llm.ainvoke(prompt)

        # Fallback safety check: ensure the LLM didn't hallucinate a service
        if result.selected_service not in rag.services:
            logger.warning(f"LLM hallucinated service '{result.selected_service}'. Falling back to first available.")
            result.selected_service = rag.services[0]

    lead.matched_service = result.selected_service
    lead.matched_service_reasoning = result.reasoning
    
    event = LeadEvent(
        lead_id=lead.id,
        event_type="service_matched",
        data={"service": result.selected_service, "reasoning": result.reasoning}
    )
    db.add(event)
    await db.commit()
    await db.refresh(lead)
    
    logger.info(f"Matched service for {lead.company_name}: {result.selected_service}")
    return lead
