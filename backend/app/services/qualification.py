"""Lead qualification scoring service."""

import logging
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from langchain_openai import ChatOpenAI

from app.config import settings
from app.models.icp import ICPProfile
from app.models.knowledge import CompanyKnowledgeStructured
from app.models.lead import Lead, LeadEvent, PipelineState

logger = logging.getLogger("salespilot.services.qualification")

class QualificationResult(BaseModel):
    score: int = Field(ge=0, le=100, description="Confidence score from 0 to 100.")
    explanation: str = Field(description="Plain-English explanation of the score referencing fit, signals, and evidence.")

async def run_qualification(lead: Lead, db: AsyncSession) -> Lead:
    """Scores a lead based on deep research facts vs ICP and RAG knowledge."""
    if lead.pipeline_state != PipelineState.RESEARCHING:
        return lead
        
    # Get ICP and Company Knowledge
    icp = (await db.execute(select(ICPProfile).where(ICPProfile.version == lead.icp_version))).scalar_one_or_none()
    rag = (await db.execute(select(CompanyKnowledgeStructured).order_by(CompanyKnowledgeStructured.created_at.desc()).limit(1))).scalar_one_or_none()
    
    if not icp or not rag:
        logger.error(f"Missing ICP or RAG data for qualification of lead {lead.id}")
        return lead

    research_facts = lead.research_data.get("facts", [])
    business_problems = lead.research_data.get("business_problems", [])
    
    if settings.is_demo_mode:
        # Mock scoring logic
        score = 85 if "Series A" in str(research_facts) else 40
        explanation = "Mock qualification: Good fit due to recent funding and CRM struggles." if score > 70 else "Mock qualification: Insufficient buying signals."
        result = QualificationResult(score=score, explanation=explanation)
    else:
        llm = ChatOpenAI(model="gpt-4o", temperature=0.2, api_key=settings.openai_api_key) # Using gpt-4o for better reasoning
        structured_llm = llm.with_structured_output(QualificationResult)
        
        prompt = (
            f"You are a strict Sales Development Representative evaluating a lead.\n"
            f"Score this lead from 0-100 based on how well it fits our ICP and services. Do NOT force a high score.\n\n"
            f"--- OUR COMPANY SERVICES (What we sell) ---\n"
            f"{rag.services}\n\n"
            f"--- OUR IDEAL CUSTOMER PROFILE ---\n"
            f"Location: {icp.target_location} | Industry: {icp.target_industry} | Size: {icp.company_size_band}\n"
            f"Special: {icp.special_targeting}\n\n"
            f"--- LEAD DEEP RESEARCH FACTS ---\n"
            f"Name: {lead.company_name}\n"
            f"Facts: {research_facts}\n"
            f"Identified Problems: {business_problems}\n\n"
            f"Evaluate ICP fit, problem fit, service fit, and buying signals. Provide the score and reasoning."
        )
        result = await structured_llm.ainvoke(prompt)

    lead.qualification_score = result.score
    lead.qualification_reasoning = result.explanation
    
    if result.score >= 70:
        lead.pipeline_state = PipelineState.QUALIFIED
        event_type = "qualified"
    else:
        lead.pipeline_state = PipelineState.NOT_QUALIFIED
        lead.is_active = False
        event_type = "disqualified"

    event = LeadEvent(
        lead_id=lead.id,
        event_type=event_type,
        data={"score": result.score, "reasoning": result.explanation}
    )
    db.add(event)
    await db.commit()
    await db.refresh(lead)
    
    logger.info(f"Qualification for {lead.company_name}: Score {result.score} -> {lead.pipeline_state}")
    return lead
