"""SDR notification service — formats and dispatches WhatsApp alerts."""

import logging
from app.adapters.whatsapp import get_whatsapp_adapter
from app.config import settings

logger = logging.getLogger("salespilot.services.notifications")

# The SDR's phone number to notify (from settings or fallback)
SDR_PHONE = getattr(settings, "sdr_whatsapp_number", "+10000000000")


async def notify_sdr(company_name: str, event_type: str, context: dict):
    """
    Formats a concise SDR summary and dispatches it via WhatsApp.

    event_type:
        - "positive_reply"
        - "meeting_requested"
        - "meeting_booked"
    """
    wa = get_whatsapp_adapter()

    if event_type == "positive_reply":
        message = (
            f"🎯 *SalesPilot Alert — Positive Reply!*\n\n"
            f"Company: *{company_name}*\n"
            f"Service: {context.get('matched_service', 'N/A')}\n"
            f"Their reply: \"{context.get('reply_snippet', '')[:120]}...\"\n\n"
            f"Next step: Qualify intent and book a meeting."
        )
    elif event_type == "meeting_requested":
        message = (
            f"📅 *SalesPilot Alert — Meeting Requested!*\n\n"
            f"Company: *{company_name}*\n"
            f"Service: {context.get('matched_service', 'N/A')}\n"
            f"Their message: \"{context.get('reply_snippet', '')[:120]}...\"\n\n"
            f"Book via: https://calendly.com/demo/meeting"
        )
    elif event_type == "meeting_booked":
        message = (
            f"🚀 *SalesPilot Alert — Meeting Confirmed!*\n\n"
            f"Company: *{company_name}*\n"
            f"Service: {context.get('matched_service', 'N/A')}\n"
            f"Contact: {context.get('contact_name', 'N/A')} ({context.get('contact_role', 'N/A')})\n"
            f"Key Fact: {context.get('top_fact', 'N/A')}\n\n"
            f"Prepare your deck and confirm timing!"
        )
    else:
        message = f"📌 SalesPilot Update — {company_name}: {event_type}"

    await wa.send_message(SDR_PHONE, message)
    logger.info(f"SDR notified about '{event_type}' for {company_name}")
