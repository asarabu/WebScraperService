from datetime import datetime
from sqlalchemy import String, Integer, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from .base import Base

class Link(Base):
    __tablename__ = "links"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    from_page_id: Mapped[int] = mapped_column(Integer, ForeignKey("pages.id"), nullable=False)

    to_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    anchor_text: Mapped[str | None] = mapped_column(String(512))
    is_internal: Mapped[bool] = mapped_column(Boolean, nullable=False)

    discovered_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        server_default=func.sysutcdatetime(),
        nullable=False,
    )