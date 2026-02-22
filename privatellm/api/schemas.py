from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ArticleGenerateRequest(BaseModel):
    topic: str = Field(..., min_length=1, description="Topic for the article")
    primary_keyword: str | None = Field(
        default=None,
        description="SEO primary keyword (optional; fills <PRIMARY_KEYWORD> placeholder)",
    )
    secondary_keywords: list[str] | None = Field(
        default=None,
        description="SEO secondary keywords (optional; fills <SECONDARY_KEYWORDS> placeholder)",
    )


class ArticleGenerateResponse(BaseModel):
    id: int | None = Field(default=None, description="Stored article id (if persistence enabled)")
    topic: str
    article: str


class ArticleReadResponse(BaseModel):
    id: int
    topic: str
    article: str
    primary_keyword: str | None = None
    secondary_keywords: list[str] = Field(default_factory=list)
    created_at: datetime


class ArticleListItemResponse(BaseModel):
    """Lightweight response for listing articles.

    Intentionally excludes the full article content so list pages can render quickly
    and fetch content only on demand.
    """

    id: int
    topic: str
    primary_keyword: str | None = None
    secondary_keywords: list[str] = Field(default_factory=list)
    created_at: datetime


class KeywordsGenerateRequest(BaseModel):
    topic: str = Field(..., min_length=1, description="Topic to generate keywords for")


class KeywordsGenerateResponse(BaseModel):
    topic: str
    primary_keyword: str
    secondary_keywords: list[str]
