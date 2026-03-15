from __future__ import annotations

from collections.abc import Iterator

from privatellm.config import Settings
from privatellm.services.article_repository import StoredArticle, list_articles


def iter_all_articles(*, settings: Settings, page_size: int = 200, max_articles: int = 2000) -> Iterator[StoredArticle]:
    """Iterate all stored articles in pages."""

    offset = 0
    yielded = 0
    while True:
        # Export should only include active, non-deleted posts.
        rows = list_articles(
            settings=settings,
            limit=page_size,
            offset=offset,
            include_deleted=False,
            include_suspended=False,
        )
        if not rows:
            return

        for r in rows:
            yield r
            yielded += 1
            if yielded >= max_articles:
                return

        offset += len(rows)
