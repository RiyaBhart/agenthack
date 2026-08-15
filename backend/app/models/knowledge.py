from sqlalchemy import JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from pgvector.sqlalchemy import Vector
from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

class CompanyKnowledgeStructured(Base, TimestampMixin, UUIDPrimaryKeyMixin):
    """Stores the LLM-extracted structured summary of the company."""
    __tablename__ = "company_knowledge_structured"

    services: Mapped[list[str]] = mapped_column(JSON, default=list)
    target_industries: Mapped[list[str]] = mapped_column(JSON, default=list)
    case_studies: Mapped[list[dict]] = mapped_column(JSON, default=list)
    pricing: Mapped[list[dict]] = mapped_column(JSON, default=list)
    tech_integrations: Mapped[list[str]] = mapped_column(JSON, default=list)
    exclusions: Mapped[list[str]] = mapped_column(JSON, default=list)


class CompanyKnowledgeChunk(Base, TimestampMixin, UUIDPrimaryKeyMixin):
    """Stores embedded chunks of the company knowledge document."""
    __tablename__ = "company_knowledge_chunks"

    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(1536), nullable=False)
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
