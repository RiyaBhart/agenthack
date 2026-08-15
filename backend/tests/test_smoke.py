"""
Smoke tests for the SalesPilot backend API.
These verify critical contract invariants without requiring live API keys.
All LLM calls are mocked via DRY_RUN / demo mode.
"""

import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch, AsyncMock

# Set test environment before importing app
import os
os.environ["DRY_RUN"] = "true"
os.environ["DATABASE_URL"] = "postgresql+asyncpg://salespilot:changeme@localhost:5432/salespilot"
os.environ["REDIS_URL"] = "redis://localhost:6379/0"
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_PASSWORD"] = "testpass"

from app.main import app


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def auth_headers():
    """HTTP Basic Auth headers for the test admin user."""
    import base64
    creds = base64.b64encode(b"admin:testpass").decode()
    return {"Authorization": f"Basic {creds}"}


@pytest.fixture
def bad_auth_headers():
    import base64
    creds = base64.b64encode(b"admin:wrongpassword").decode()
    return {"Authorization": f"Basic {creds}"}


# ─────────────────────────────────────────────────────────────────────────────
# Health
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_health_returns_200():
    """The /health endpoint must always be reachable."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert "status" in body


# ─────────────────────────────────────────────────────────────────────────────
# Auth
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_leads_require_auth():
    """Protected routes must return 401 without credentials."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/leads")
    # Either 401 Unauthorized or 403 Forbidden is acceptable
    assert resp.status_code in (401, 403)


@pytest.mark.asyncio
async def test_wrong_password_rejected(bad_auth_headers):
    """Wrong password must be rejected."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/leads", headers=bad_auth_headers)
    assert resp.status_code == 401


# ─────────────────────────────────────────────────────────────────────────────
# Config / demo mode
# ─────────────────────────────────────────────────────────────────────────────

def test_demo_mode_is_true_when_dry_run():
    """is_demo_mode must be True when DRY_RUN=true is set."""
    from app.config import Settings
    s = Settings(dry_run=True, openai_api_key="sk-real-key")
    assert s.is_demo_mode is True


def test_demo_mode_is_true_when_no_key():
    """is_demo_mode must be True when OPENAI_API_KEY is empty."""
    from app.config import Settings
    s = Settings(dry_run=False, openai_api_key="")
    assert s.is_demo_mode is True


def test_demo_mode_is_false_with_real_key_and_no_dry_run():
    """is_demo_mode must be False when a real key is set and DRY_RUN=false."""
    from app.config import Settings
    s = Settings(dry_run=False, openai_api_key="sk-actualkeyhere123")
    assert s.is_demo_mode is False


# ─────────────────────────────────────────────────────────────────────────────
# Mock Adapters
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_mock_email_adapter_returns_thread_id():
    """MockEmailAdapter must return a non-empty thread ID string."""
    from app.adapters.email import MockEmailAdapter
    adapter = MockEmailAdapter()
    thread_id = await adapter.send("test@example.com", "Subject", "Body text")
    assert isinstance(thread_id, str)
    assert len(thread_id) > 0


@pytest.mark.asyncio
async def test_mock_whatsapp_adapter_returns_true():
    """MockWhatsAppAdapter must return True."""
    from app.adapters.whatsapp import MockWhatsAppAdapter
    adapter = MockWhatsAppAdapter()
    result = await adapter.send_message("+10000000000", "Test alert")
    assert result is True


@pytest.mark.asyncio
async def test_mock_enrichment_returns_contacts():
    """MockEnrichmentAdapter must return a list with name/role/email."""
    from app.adapters.enrichment import MockEnrichmentAdapter
    adapter = MockEnrichmentAdapter()
    contacts = await adapter.find_contacts("Acme Inc", ["CTO", "VP of Sales"])
    assert len(contacts) == 2
    assert contacts[0]["name"]
    assert contacts[0]["role"] == "CTO"
    assert "@" in contacts[0]["email"]


# ─────────────────────────────────────────────────────────────────────────────
# Pipeline State Machine
# ─────────────────────────────────────────────────────────────────────────────

def test_pipeline_state_values():
    """All expected pipeline states must exist in the enum."""
    from app.models.lead import PipelineState
    required_states = [
        "DISCOVERED", "POTENTIAL", "RESEARCHING", "QUALIFIED",
        "CONTACTED", "INTERESTED", "NOT_QUALIFIED", "NOT_INTERESTED",
        "MEETING_SCHEDULED"
    ]
    for state in required_states:
        assert hasattr(PipelineState, state), f"Missing pipeline state: {state}"


# ─────────────────────────────────────────────────────────────────────────────
# Notifications
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_notify_sdr_positive_reply():
    """notify_sdr must call the adapter's send_message exactly once."""
    with patch("app.services.notifications.get_whatsapp_adapter") as mock_factory:
        mock_adapter = AsyncMock()
        mock_adapter.send_message = AsyncMock(return_value=True)
        mock_factory.return_value = mock_adapter

        from app.services.notifications import notify_sdr
        await notify_sdr(
            company_name="Acme Corp",
            event_type="positive_reply",
            context={"matched_service": "CRM Pro", "reply_snippet": "Sounds great!"}
        )
        mock_adapter.send_message.assert_called_once()
        # Verify the message body contains the company name
        call_args = mock_adapter.send_message.call_args[0]
        assert "Acme Corp" in call_args[1]
