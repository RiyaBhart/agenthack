"""Deep research service."""

import logging
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from langchain_openai import ChatOpenAI

from app.config import settings
from app.models.lead import Lead, LeadEvent, PipelineState
from app.adapters.search import get_search_adapter

logger = logging.getLogger("salespilot.services.research")

class Fact(BaseModel):
    claim: str = Field(description="A specific, verifiable fact about the company (e.g., 'Raised Series A', 'Uses Salesforce', 'VP of Sales is John Doe').")
    source_url: str = Field(description="The URL where this fact was found.")

class DeepResearchResult(BaseModel):
    facts: list[Fact] = Field(description="List of facts extracted from the research.")
    business_problems: list[str] = Field(description="Potential business problems or buying signals identified.")

async def run_deep_research(lead: Lead, db: AsyncSession) -> Lead:
    """Performs deep research on a potential lead and extracts cited facts."""
    if lead.pipeline_state != PipelineState.POTENTIAL:
        return lead
        
    lead.pipeline_state = PipelineState.RESEARCHING
    await db.commit()
    
    logger.info(f"Starting deep research for {lead.company_name}")
    
    # 1. Gather raw data via Tavily Search
    search_adapter = get_search_adapter()
    queries = [
        f"{lead.company_name} company profile OR overview",
        f"{lead.company_name} recent news OR press release OR funding",
        f"{lead.company_name} key people OR executive team"
    ]
    
    raw_results = []
    if settings.is_demo_mode:
        # Mock research gathering
        raw_results.append({
            "url": "https://news.example.com", 
            "content": f"{lead.company_name} recently announced a $10M Series A round and is heavily hiring for their go-to-market team. They currently struggle with scaling their outdated CRM."
        })
    else:
        for q in queries:
            res = await search_adapter.search_companies(q, limit=2)
            raw_results.extend(res)
            
    # Compile text for LLM
    context_text = "\n\n".join([f"Source: {r.get('url')}\nContent: {r.get('content')}" for r in raw_results])
    
    # 2. Extract strictly cited facts
    if settings.is_demo_mode:
        extracted = DeepResearchResult(
            facts=[
                Fact(claim=f"{lead.company_name} raised a $10M Series A.", source_url="https://news.example.com"),
                Fact(claim="They are hiring for GTM roles.", source_url="https://news.example.com")
            ],
            business_problems=["Struggling to scale outdated CRM."]
        )
    else:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.1, api_key=settings.openai_api_key)
        structured_llm = llm.with_structured_output(DeepResearchResult)
        
        prompt = (
            f"You are a sales researcher. Analyze the following search results for {lead.company_name}.\n"
            f"Extract verifiable facts (funding, tech stack, key people, size). "
            f"EVERY fact MUST include the exact source URL it was found in. Do not invent facts.\n\n"
            f"Search Results:\n{context_text}"
        )
        extracted = await structured_llm.ainvoke(prompt)
        
    # 3. Store results
    lead.research_data = extracted.model_dump()
    
    # Log event
    event = LeadEvent(
        lead_id=lead.id,
        event_type="deep_research_completed",
        data={"fact_count": len(extracted.facts)}
    )
    db.add(event)
    await db.commit()
    await db.refresh(lead)
    
    logger.info(f"Deep research completed for {lead.company_name}. Extracted {len(extracted.facts)} facts.")
    return lead
