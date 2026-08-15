from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

class ICPProfile(Base, TimestampMixin, UUIDPrimaryKeyMixin):
    """Append-only versioned table for the Ideal Customer Profile."""
    __tablename__ = "icp_profiles"

    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    target_location: Mapped[str] = mapped_column(String, nullable=False)
    target_industry: Mapped[str] = mapped_column(String, nullable=False)
    company_size_band: Mapped[str] = mapped_column(String, nullable=False)
    special_targeting: Mapped[str] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
