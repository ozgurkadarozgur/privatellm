from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select

from privatellm.config import Settings
from privatellm.db import session_scope
from privatellm.models.article import Article


@dataclass(frozen=True)
class StoredArticle:
    id: int
    topic: str
    content: str
    primary_keyword: Optional[str]
    secondary_keywords: list[str]
    created_at: datetime
    status: str
    deleted_at: Optional[datetime]


def _serialize_secondary_keywords(secondary_keywords: Optional[list[str]]) -> Optional[str]:
    if not secondary_keywords:
        return None
    items = [k.strip() for k in secondary_keywords if k and k.strip()]
    return ",".join(items) if items else None


def _parse_secondary_keywords(value: Optional[str]) -> list[str]:
    if not value:
        return []
    return [v.strip() for v in value.split(",") if v.strip()]


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    """Normalize datetimes to timezone-aware UTC.

    MySQL may return naive datetimes. If tzinfo is missing, we assume the stored
    value represents UTC.
    """

    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _stored_from_row(row: Article) -> StoredArticle:
    return StoredArticle(
        id=row.id,
        topic=row.topic,
        content=row.content,
        primary_keyword=row.primary_keyword,
        secondary_keywords=_parse_secondary_keywords(row.secondary_keywords),
        created_at=_ensure_utc(row.created_at) or row.created_at,
        status=getattr(row, "status", "active") or "active",
        deleted_at=_ensure_utc(getattr(row, "deleted_at", None)),
    )


def create_article(
    *,
    settings: Settings,
    topic: str,
    content: str,
    primary_keyword: Optional[str],
    secondary_keywords: Optional[list[str]],
) -> StoredArticle:
    with session_scope(settings) as session:
        row = Article(
            topic=topic,
            content=content,
            primary_keyword=(primary_keyword or None),
            secondary_keywords=_serialize_secondary_keywords(secondary_keywords),
            status="active",
            deleted_at=None,
        )
        session.add(row)
        session.flush()  # assign PK
        session.refresh(row)
        return _stored_from_row(row)


def get_article(*, settings: Settings, article_id: int, include_deleted: bool = False) -> Optional[StoredArticle]:
    with session_scope(settings) as session:
        row = session.get(Article, article_id)
        if row is None:
            return None
        if not include_deleted and getattr(row, "deleted_at", None) is not None:
            return None
        return _stored_from_row(row)


def list_articles(
    *,
    settings: Settings,
    limit: int = 50,
    offset: int = 0,
    include_deleted: bool = False,
    include_suspended: bool = True,
) -> list[StoredArticle]:
    limit = max(1, min(limit, 200))
    offset = max(0, offset)

    with session_scope(settings) as session:
        stmt = select(Article)
        if not include_deleted:
            stmt = stmt.where(Article.deleted_at.is_(None))
        if not include_suspended:
            stmt = stmt.where(Article.status == "active")

        stmt = stmt.order_by(Article.id.desc()).limit(limit).offset(offset)
        rows = session.execute(stmt).scalars().all()
        return [
            _stored_from_row(r)
            for r in rows
        ]


def soft_delete_article(*, settings: Settings, article_id: int) -> bool:
    """Soft delete: set deleted_at timestamp."""

    with session_scope(settings) as session:
        row = session.get(Article, article_id)
        if row is None:
            return False
        if getattr(row, "deleted_at", None) is not None:
            return True
        row.deleted_at = datetime.utcnow()
        return True


def set_article_status(*, settings: Settings, article_id: int, status: str) -> bool:
    if status not in {"active", "suspended"}:
        raise ValueError("Invalid status")

    with session_scope(settings) as session:
        row = session.get(Article, article_id)
        if row is None:
            return False
        if getattr(row, "deleted_at", None) is not None:
            return False
        row.status = status
        return True


def update_article(
    *,
    settings: Settings,
    article_id: int,
    topic: Optional[str] = None,
    content: Optional[str] = None,
    created_at: Optional[datetime] = None,
) -> Optional[StoredArticle]:
    """Update mutable fields on an article."""

    with session_scope(settings) as session:
        row = session.get(Article, article_id)
        if row is None:
            return None
        if getattr(row, "deleted_at", None) is not None:
            return None

        if topic is not None:
            t = topic.strip()
            if not t:
                raise ValueError("topic must be non-empty")
            row.topic = t
        if content is not None:
            c = content.strip()
            if not c:
                raise ValueError("content must be non-empty")
            row.content = c
        if created_at is not None:
            row.created_at = created_at

        session.flush()
        session.refresh(row)
        return _stored_from_row(row)
