"""Lead discovery service."""

import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from langchain_openai import ChatOpenAI

from app.config import settings
from app.models.icp import ICPProfile
from app.models.lead import Lead, LeadEvent, PipelineState
from app.adapters.search import get_search_adapter

logger = logging.getLogger("salespilot.services.discovery")

async def discover_leads(db: AsyncSession) -> list[Lead]:
    """Generates a search query from the active ICP, runs search, and creates leads."""
    
    # 1. Get active ICP
    icp = (await db.execute(select(ICPProfile).where(ICPProfile.is_active == True).limit(1))).scalar_one_or_none()
    if not icp:
        logger.warning("No active ICP found. Cannot discover leads.")
        return []

    # 2. Generate search query using LLM
    if settings.is_demo_mode:
        search_query = f"{icp.target_industry} companies in {icp.target_location}"
    else:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.2, api_key=settings.openai_api_key)
        prompt = (
            f"Generate a highly targeted web search query to find lists or directories of companies "
            f"matching this Ideal Customer Profile:\n"
            f"Location: {icp.target_location}\n"
            f"Industry: {icp.target_industry}\n"
            f"Size: {icp.company_size_band}\n"
            f"Special: {icp.special_targeting or 'None'}\n\n"
            f"Return ONLY the search query string, nothing else."
        )
        response = await llm.ainvoke(prompt)
        search_query = response.content.strip().strip('"').strip("'")
        
    logger.info(f"Generated search query: {search_query}")

    # 3. Search using adapter
    search_adapter = get_search_adapter()
    results = await search_adapter.search_companies(search_query, limit=5)

    # 4. Create leads
    new_leads = []
    for res in results:
        # Check if lead already exists by URL
        existing = (await db.execute(select(Lead).where(Lead.company_url == res.get("url")))).scalar_one_or_none()
        if existing:
            continue
            
        lead = Lead(
            company_name=res.get("title", "Unknown Company"),
            company_url=res.get("url", ""),
            pipeline_state=PipelineState.DISCOVERED,
            icp_version=icp.version,
            discovery_data=res
        )
        db.add(lead)
        
        # Log event
        event = LeadEvent(
            lead=lead,
            event_type="discovered",
            data={"search_query": search_query, "snippet": res.get("content")}
        )
        db.add(event)
        new_leads.append(lead)

    await db.commit()
    for lead in new_leads:
        await db.refresh(lead)
        
    logger.info(f"Discovered {len(new_leads)} new leads.")
    return new_leads
