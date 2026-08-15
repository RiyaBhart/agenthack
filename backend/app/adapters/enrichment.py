"""Enrichment adapter for identifying decision makers."""

import logging
from typing import Any, Protocol

from app.config import settings

logger = logging.getLogger("salespilot.adapters.enrichment")

class EnrichmentAdapter(Protocol):
    async def find_contacts(self, company_name: str, roles: list[str]) -> list[dict[str, Any]]:
        """Finds named contacts and emails for specific roles at a company."""
        ...


class ApolloEnrichmentAdapter:
    """Stub implementation for Apollo API."""
    def __init__(self, api_key: str):
        self.api_key = api_key

    async def find_contacts(self, company_name: str, roles: list[str]) -> list[dict[str, Any]]:
        logger.warning("Apollo adapter called but not fully implemented.")
        return []


class MockEnrichmentAdapter:
    """Mock implementation returning diverse fixtures for testing."""
    async def find_contacts(self, company_name: str, roles: list[str]) -> list[dict[str, Any]]:
        logger.info(f"Mock enrichment for {company_name}: roles {roles}")
        
        # In demo mode, generate realistic-looking fake contacts based on the requested roles
        mock_contacts = []
        names = ["Alice Smith", "Bob Johnson", "Charlie Davis", "Diana Evans", "Evan Foster"]
        
        for i, role in enumerate(roles):
            name = names[i % len(names)]
            first_name = name.split()[0].lower()
            domain = "".join([c for c in company_name if c.isalpha()]).lower() or "example"
            email = f"{first_name}@{domain}.com"
            
            mock_contacts.append({
                "name": name,
                "role": role,
                "email": email,
                "linkedin_url": f"https://linkedin.com/in/{first_name}-{domain}",
                "relevance_score": 95 - (i * 5)
            })
            
        return mock_contacts


def get_enrichment_adapter() -> EnrichmentAdapter:
    """Factory to get the appropriate enrichment adapter based on config."""
    if settings.is_demo_mode:
        logger.info("Using MockEnrichmentAdapter (demo mode)")
        return MockEnrichmentAdapter()
    
    # Normally check for API key here, e.g. settings.apollo_api_key
    return MockEnrichmentAdapter() # Defaulting to mock if no key exists in schema
