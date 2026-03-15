from __future__ import annotations

from datetime import datetime

from typing import Optional

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from privatellm.db import Base


class Article(Base):
    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    topic: Mapped[str] = mapped_column(String(255), nullable=False)
    primary_keyword: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    secondary_keywords: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    content: Mapped[str] = mapped_column(Text, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    # Article lifecycle
    # - status: "active" (default) or "suspended"
    # - deleted_at: soft delete marker (NULL means visible)
    status: Mapped[str] = mapped_column(String(32), nullable=False, server_default="active")
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Best-effort audit field (not used by business logic yet, but helpful).
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
