"""Email adapter for outreach."""

import logging
import uuid
from typing import Protocol

from app.config import settings

logger = logging.getLogger("salespilot.adapters.email")

class EmailAdapter(Protocol):
    async def send(self, to_email: str, subject: str, body: str) -> str:
        """Sends an email and returns the message/thread ID."""
        ...


class ResendEmailAdapter:
    """Uses Resend to send real emails."""
    def __init__(self, api_key: str):
        import resend
        resend.api_key = api_key
        self.resend = resend

    async def send(self, to_email: str, subject: str, body: str) -> str:
        logger.info(f"Sending real email via Resend to {to_email}")
        try:
            # Resend requires a verified domain in production. 
            # We use a placeholder here for the hackathon.
            params = {
                "from": "Acme Sales <onboarding@resend.dev>",
                "to": [to_email],
                "subject": subject,
                "text": body,
            }
            email = self.resend.Emails.send(params)
            return email.get("id", str(uuid.uuid4()))
        except Exception as e:
            logger.error(f"Resend email failed: {e}")
            return str(uuid.uuid4())


class MockEmailAdapter:
    """Mocks sending an email, logging to stdout instead to prevent spam in demo mode."""
    async def send(self, to_email: str, subject: str, body: str) -> str:
        msg_id = f"mock_thread_{uuid.uuid4().hex[:8]}"
        logger.info("=" * 40)
        logger.info(f"MOCK EMAIL SENT [ID: {msg_id}]")
        logger.info(f"To: {to_email}")
        logger.info(f"Subject: {subject}")
        logger.info(f"Body:\n{body}")
        logger.info("=" * 40)
        return msg_id


def get_email_adapter() -> EmailAdapter:
    """Factory to get the email adapter."""
    if settings.is_demo_mode or not settings.resend_api_key:
        logger.info("Using MockEmailAdapter (demo mode)")
        return MockEmailAdapter()
    return ResendEmailAdapter(api_key=settings.resend_api_key)
