import uuid
from sqlalchemy import Boolean, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

class PipelineState(str):
    DISCOVERED = "discovered"
    POTENTIAL = "potential"
    RESEARCHING = "researching"
    QUALIFIED = "qualified"
    CONTACTED = "contacted"
    INTERESTED = "interested"
    MEETING_SCHEDULED = "meeting_scheduled"
    CONVERTED = "converted"
    NOT_QUALIFIED = "not_qualified"
    NOT_INTERESTED = "not_interested"
    DO_NOT_CONTACT = "do_not_contact"


class Lead(Base, TimestampMixin, UUIDPrimaryKeyMixin):
    """Tracks a company through the sales pipeline."""
    __tablename__ = "leads"

    company_name: Mapped[str] = mapped_column(String, nullable=False)
    company_url: Mapped[str] = mapped_column(String, nullable=True)
    pipeline_state: Mapped[str] = mapped_column(String, nullable=False, default=PipelineState.DISCOVERED)
    icp_version: Mapped[int] = mapped_column(Integer, nullable=False)
    
    # Store initial discovery data (e.g., search snippet)
    discovery_data: Mapped[dict] = mapped_column(JSONB, nullable=True, default=dict)
    
    # Store structured facts gathered during deep research
    research_data: Mapped[dict] = mapped_column(JSONB, nullable=True, default=dict)
    
    # Store qualification results
    qualification_score: Mapped[int] = mapped_column(Integer, nullable=True)
    qualification_reasoning: Mapped[str] = mapped_column(Text, nullable=True)
    
    # Store matched service and reasoning
    matched_service: Mapped[str] = mapped_column(String, nullable=True)
    matched_service_reasoning: Mapped[str] = mapped_column(Text, nullable=True)
    
    # Store identified decision makers
    contacts: Mapped[list[dict]] = mapped_column(JSONB, nullable=True, default=list)
    
    # False if the lead is in a terminal negative state
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    events = relationship("LeadEvent", back_populates="lead", cascade="all, delete-orphan")


class LeadEvent(Base, TimestampMixin, UUIDPrimaryKeyMixin):
    """Stores the history of actions on a lead, implementing Long-Term Memory."""
    __tablename__ = "lead_events"

    lead_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), nullable=False)
    event_type: Mapped[str] = mapped_column(String, nullable=False)
    data: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    lead = relationship("Lead", back_populates="events")
