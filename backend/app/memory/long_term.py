"""Long-term memory — Postgres-backed, persistent across restarts.

Stores: company history, contacts, emails sent, replies, objections,
lead scores over time, follow-ups, meetings, final sales status.
This is what the pipeline board reads from.

Models will be added in checkpoint 2+ as each feature is built.
This module provides the query/store interface.
"""

import logging
from typing import Any
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import async_session

logger = logging.getLogger("salespilot.memory.long_term")


class LongTermMemory:
    """Postgres-backed persistent memory for the sales pipeline.

    Each method accepts an optional session for transactional grouping;
    if none provided, creates its own session.
    """

    async def store_event(
        self,
        entity_type: str,
        entity_id: UUID | str,
        event_type: str,
        data: dict[str, Any],
        session: AsyncSession | None = None,
    ) -> None:
        """Store a pipeline event (generic — specific methods below will wrap this).

        This is a stub — the actual table/model comes in checkpoint 2.
        For now it logs and returns so the interface is exercisable.
        """
        logger.info(
            "LTM event: %s/%s — %s",
            entity_type,
            str(entity_id)[:8],
            event_type,
        )
        # TODO: Insert into pipeline_events table once model exists

    async def get_lead_history(
        self,
        lead_id: UUID | str,
        session: AsyncSession | None = None,
    ) -> list[dict[str, Any]]:
        """Retrieve full history for a lead — research, scores, outreach, etc.

        Stub — returns empty list until models are built.
        """
        logger.debug("LTM query: lead history for %s", str(lead_id)[:8])
        return []

    async def get_pipeline_counts(
        self,
        session: AsyncSession | None = None,
    ) -> dict[str, int]:
        """Count leads in each pipeline state — feeds the Kanban board."""
        
        async def _query(db_session: AsyncSession) -> dict[str, int]:
            from sqlalchemy import func
            from app.models.lead import Lead, PipelineState
            
            result = await db_session.execute(
                select(Lead.pipeline_state, func.count(Lead.id))
                .group_by(Lead.pipeline_state)
            )
            counts = {state: 0 for state in PipelineState.__dict__.values() if isinstance(state, str) and not state.startswith("__")}
            
            for state, count in result.all():
                counts[state] = count
            return counts

        if session:
            return await _query(session)
        else:
            async with async_session() as new_session:
                return await _query(new_session)


# Module-level singleton
long_term_memory = LongTermMemory()
