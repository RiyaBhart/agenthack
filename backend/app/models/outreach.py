import uuid
from sqlalchemy import Boolean, ForeignKey, String, Text, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

class OutreachEmail(Base, TimestampMixin, UUIDPrimaryKeyMixin):
    """Tracks emails sent to and received from decision-makers."""
    __tablename__ = "outreach_emails"

    lead_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), nullable=False)
    
    # Contact Info
    contact_name: Mapped[str] = mapped_column(String, nullable=False)
    contact_email: Mapped[str] = mapped_column(String, nullable=False)
    contact_role: Mapped[str] = mapped_column(String, nullable=False)
    
    # Context used for generation
    matched_service: Mapped[str] = mapped_column(String, nullable=True)
    evidence_used: Mapped[list[dict]] = mapped_column(JSONB, nullable=True, default=list)
    
    # Email Content
    subject: Mapped[str] = mapped_column(String, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Threading and Direction
    is_inbound: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    thread_id: Mapped[str] = mapped_column(String, nullable=True)
    
    # For inbound replies
    classification: Mapped[str] = mapped_column(String, nullable=True)
    
    sent_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    lead = relationship("Lead")
