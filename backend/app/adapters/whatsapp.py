"""WhatsApp notification adapter."""

import logging
from typing import Protocol

from app.config import settings

logger = logging.getLogger("salespilot.adapters.whatsapp")


class WhatsAppAdapter(Protocol):
    async def send_message(self, to_number: str, message: str) -> bool:
        """Sends a WhatsApp message. Returns True on success."""
        ...


class TwilioWhatsAppAdapter:
    """Production adapter using Twilio WhatsApp API."""
    def __init__(self, account_sid: str, auth_token: str, from_number: str):
        from twilio.rest import Client
        self.client = Client(account_sid, auth_token)
        self.from_number = from_number

    async def send_message(self, to_number: str, message: str) -> bool:
        try:
            self.client.messages.create(
                from_=f"whatsapp:{self.from_number}",
                body=message,
                to=f"whatsapp:{to_number}"
            )
            logger.info(f"WhatsApp message sent to {to_number}")
            return True
        except Exception as e:
            logger.error(f"Twilio WhatsApp failed: {e}")
            return False


class MockWhatsAppAdapter:
    """Mock adapter for demo mode — logs the message prominently instead of sending."""
    async def send_message(self, to_number: str, message: str) -> bool:
        logger.info("=" * 60)
        logger.info("📱 WHATSAPP NOTIFICATION TO SDR")
        logger.info(f"   To: {to_number}")
        logger.info(f"   Message:\n{message}")
        logger.info("=" * 60)
        return True


def get_whatsapp_adapter() -> WhatsAppAdapter:
    """Factory function returning the correct adapter based on config."""
    if settings.is_demo_mode or not getattr(settings, "twilio_account_sid", None):
        logger.info("Using MockWhatsAppAdapter (demo mode)")
        return MockWhatsAppAdapter()
    return TwilioWhatsAppAdapter(
        account_sid=settings.twilio_account_sid,
        auth_token=settings.twilio_auth_token,
        from_number=settings.twilio_whatsapp_from
    )
