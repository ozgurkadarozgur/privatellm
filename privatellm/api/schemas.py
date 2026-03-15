from __future__ import annotations

from datetime import datetime

from typing import Literal, Optional

from pydantic import BaseModel, Field


class ArticleGenerateRequest(BaseModel):
    topic: str = Field(..., min_length=1, description="Topic for the article")
    primary_keyword: Optional[str] = Field(
        default=None,
        description="SEO primary keyword (optional; fills <PRIMARY_KEYWORD> placeholder)",
    )
    secondary_keywords: Optional[list[str]] = Field(
        default=None,
        description="SEO secondary keywords (optional; fills <SECONDARY_KEYWORDS> placeholder)",
    )


class ArticleGenerateResponse(BaseModel):
    id: Optional[int] = Field(default=None, description="Stored article id (if persistence enabled)")
    topic: str
    article: str


class ArticleReadResponse(BaseModel):
    id: int
    topic: str
    article: str
    primary_keyword: Optional[str] = None
    secondary_keywords: list[str] = Field(default_factory=list)
    created_at: datetime
    status: Literal["active", "suspended"] = "active"


class ArticleListItemResponse(BaseModel):
    """Lightweight response for listing articles.

    Intentionally excludes the full article content so list pages can render quickly
    and fetch content only on demand.
    """

    id: int
    topic: str
    primary_keyword: Optional[str] = None
    secondary_keywords: list[str] = Field(default_factory=list)
    created_at: datetime
    status: Literal["active", "suspended"] = "active"


class ArticleUpdateRequest(BaseModel):
    """Update mutable article fields.

    - topic/content are trimmed; empty strings rejected.
    - created_at should be an ISO-8601 datetime.
    """

    topic: Optional[str] = None
    article: Optional[str] = None
    created_at: Optional[datetime] = None


class KeywordsGenerateRequest(BaseModel):
    topic: str = Field(..., min_length=1, description="Topic to generate keywords for")


class KeywordsGenerateResponse(BaseModel):
    topic: str
    primary_keyword: str
    secondary_keywords: list[str]
