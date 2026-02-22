from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select

from privatellm.config import Settings
from privatellm.db import session_scope
from privatellm.models.article import Article


@dataclass(frozen=True)
class StoredArticle:
    id: int
    topic: str
    content: str
    primary_keyword: str | None
    secondary_keywords: list[str]
    created_at: datetime


def _serialize_secondary_keywords(secondary_keywords: list[str] | None) -> str | None:
    if not secondary_keywords:
        return None
    items = [k.strip() for k in secondary_keywords if k and k.strip()]
    return ",".join(items) if items else None


def _parse_secondary_keywords(value: str | None) -> list[str]:
    if not value:
        return []
    return [v.strip() for v in value.split(",") if v.strip()]


def create_article(
    *,
    settings: Settings,
    topic: str,
    content: str,
    primary_keyword: str | None,
    secondary_keywords: list[str] | None,
) -> StoredArticle:
    with session_scope(settings) as session:
        row = Article(
            topic=topic,
            content=content,
            primary_keyword=(primary_keyword or None),
            secondary_keywords=_serialize_secondary_keywords(secondary_keywords),
        )
        session.add(row)
        session.flush()  # assign PK
        session.refresh(row)
        return StoredArticle(
            id=row.id,
            topic=row.topic,
            content=row.content,
            primary_keyword=row.primary_keyword,
            secondary_keywords=_parse_secondary_keywords(row.secondary_keywords),
            created_at=row.created_at,
        )


def get_article(*, settings: Settings, article_id: int) -> StoredArticle | None:
    with session_scope(settings) as session:
        row = session.get(Article, article_id)
        if row is None:
            return None
        return StoredArticle(
            id=row.id,
            topic=row.topic,
            content=row.content,
            primary_keyword=row.primary_keyword,
            secondary_keywords=_parse_secondary_keywords(row.secondary_keywords),
            created_at=row.created_at,
        )


def list_articles(*, settings: Settings, limit: int = 50, offset: int = 0) -> list[StoredArticle]:
    limit = max(1, min(limit, 200))
    offset = max(0, offset)

    with session_scope(settings) as session:
        stmt = select(Article).order_by(Article.id.desc()).limit(limit).offset(offset)
        rows = session.execute(stmt).scalars().all()
        return [
            StoredArticle(
                id=r.id,
                topic=r.topic,
                content=r.content,
                primary_keyword=r.primary_keyword,
                secondary_keywords=_parse_secondary_keywords(r.secondary_keywords),
                created_at=r.created_at,
            )
            for r in rows
        ]
