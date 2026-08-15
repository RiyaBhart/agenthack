"""Outreach generation and sending service."""

import logging
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from langchain_openai import ChatOpenAI

from app.config import settings
from app.models.lead import Lead, LeadEvent, PipelineState
from app.models.outreach import OutreachEmail
from app.adapters.email import get_email_adapter

logger = logging.getLogger("salespilot.services.outreach")

class OutreachDraft(BaseModel):
    subject: str = Field(description="Catchy but professional email subject.")
    body: str = Field(description="The email body text.")
    evidence_used: list[str] = Field(description="Strict list of specific RAG or Deep Research facts referenced in this email. DO NOT INVENT.")

async def generate_and_send_outreach(lead: Lead, db: AsyncSession, is_followup: bool = False):
    """Drafts and sends personalized emails to the lead's contacts."""
    if lead.pipeline_state not in (PipelineState.QUALIFIED, PipelineState.CONTACTED):
        return
        
    if not lead.contacts:
        logger.warning(f"No contacts found for {lead.company_name}")
        return

    logger.info(f"Generating {'follow-up ' if is_followup else ''}outreach for {lead.company_name}")
    
    email_adapter = get_email_adapter()
    llm = ChatOpenAI(model="gpt-4o", temperature=0.4, api_key=settings.openai_api_key)
    structured_llm = llm.with_structured_output(OutreachDraft)

    for contact in lead.contacts:
        prompt = (
            f"Write a {'follow-up ' if is_followup else 'cold '}outreach email to a potential B2B client.\n"
            f"You MUST base the email ONLY on the following facts. DO NOT invent metrics, features, or pain points.\n\n"
            f"--- CONTACT ---\n"
            f"Name: {contact.get('name')} | Role: {contact.get('role')}\n"
            f"Company: {lead.company_name}\n\n"
            f"--- WHAT WE ARE SELLING ---\n"
            f"{lead.matched_service}\n"
            f"Why it fits: {lead.matched_service_reasoning}\n\n"
            f"--- RESEARCH EVIDENCE ---\n"
            f"{lead.research_data.get('facts', [])}\n\n"
            f"--- INSTRUCTIONS ---\n"
            f"1. Make it concise and conversational.\n"
            f"2. Tailor the tone to their specific role ({contact.get('role')}).\n"
            f"3. {'Acknowledge you previously reached out. ' if is_followup else ''}"
            f"4. Include this booking link at the end: 'https://calendly.com/demo/meeting'\n"
            f"5. List the EXACT evidence facts you relied on in the 'evidence_used' field."
        )
        
        if settings.is_demo_mode and not settings.openai_api_key:
            # Fallback if no key at all (edge case)
            draft = OutreachDraft(
                subject=f"{'Follow up: ' if is_followup else ''}Ideas for {lead.company_name}",
                body=f"Hi {contact.get('name')},\n\nI saw your recent Series A and thought {lead.matched_service} could help you scale.\n\nLet's chat: https://calendly.com/demo/meeting",
                evidence_used=["Series A funding"]
            )
        else:
            draft = await structured_llm.ainvoke(prompt)

        # Send email
        thread_id = await email_adapter.send(contact.get("email"), draft.subject, draft.body)

        # Store record
        outreach = OutreachEmail(
            lead_id=lead.id,
            contact_name=contact.get("name"),
            contact_email=contact.get("email"),
            contact_role=contact.get("role"),
            matched_service=lead.matched_service,
            evidence_used=draft.evidence_used,
            subject=draft.subject,
            body=draft.body,
            is_inbound=False,
            thread_id=thread_id
        )
        db.add(outreach)

    # Update state
    lead.pipeline_state = PipelineState.CONTACTED
    
    event = LeadEvent(
        lead_id=lead.id,
        event_type="outreach_sent",
        data={"is_followup": is_followup, "contacts_emailed": len(lead.contacts)}
    )
    db.add(event)
    await db.commit()
    await db.refresh(lead)
    
    logger.info(f"Outreach sent for {lead.company_name}")
    return lead
