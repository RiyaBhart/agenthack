"""Search adapters for lead discovery and deep research."""

import logging
from typing import Any, Protocol

from app.config import settings

logger = logging.getLogger("salespilot.adapters.search")

class SearchAdapter(Protocol):
    async def search_companies(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        """Search for companies based on a query. Returns a list of structured results."""
        ...


class TavilySearchAdapter:
    """Real implementation using Tavily API."""
    def __init__(self, api_key: str):
        from tavily import AsyncTavilyClient
        self.client = AsyncTavilyClient(api_key=api_key)

    async def search_companies(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        logger.info(f"Tavily search: '{query}'")
        try:
            response = await self.client.search(
                query=query, 
                search_depth="advanced", 
                max_results=limit
            )
            return response.get("results", [])
        except Exception as e:
            logger.error(f"Tavily search failed: {e}")
            return []


class MockSearchAdapter:
    """Mock implementation returning diverse fixtures for testing the pipeline."""
    async def search_companies(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        logger.info(f"Mock search: '{query}'")
        return [
            {
                "title": "TechFlow Inc. - B2B SaaS Workflow Automation",
                "url": "https://techflow.example.com",
                "content": "TechFlow is a B2B SaaS company based in New York. We provide workflow automation software for mid-sized enterprises (50-200 employees). We recently raised a Series A and are expanding our sales team."
            },
            {
                "title": "Bob's Local Bakery",
                "url": "https://bobsbakery.example.com",
                "content": "Bob's Local Bakery provides the best fresh bread and pastries in downtown Austin. A family-owned B2C business with 5 employees."
            },
            {
                "title": "CloudScale Systems",
                "url": "https://cloudscale.example.com",
                "content": "CloudScale Systems offers cloud infrastructure management for large B2B clients in San Francisco. Company size: 500+ employees. Currently migrating to a new CRM."
            },
            {
                "title": "Zenith Marketing Agency",
                "url": "https://zenithmarketing.example.com",
                "content": "Zenith Marketing is a boutique agency in London serving B2B SaaS startups. Team of 15 people helping you generate leads and content."
            },
            {
                "title": "Acme Widgets",
                "url": "https://acmewidgets.example.com",
                "content": "Acme Widgets manufactures physical widgets for industrial use. Based in Ohio, 150 employees."
            }
        ][:limit]


def get_search_adapter() -> SearchAdapter:
    """Factory to get the appropriate search adapter based on config."""
    if settings.is_demo_mode or not settings.tavily_api_key:
        logger.info("Using MockSearchAdapter (demo mode or missing API key)")
        return MockSearchAdapter()
    return TavilySearchAdapter(api_key=settings.tavily_api_key)
