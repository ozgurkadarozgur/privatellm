from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi import HTTPException

from privatellm.config import Settings, load_env
from privatellm.services.article_service import ArticleRequest, generate_article_with_keywords, generate_keywords
from privatellm.services.article_repository import create_article, get_article, list_articles
from privatellm.services.astro_blog_export import AstroBlogExportOptions, build_astro_blog_zip
from privatellm.services.astro_blog_export_repository import iter_all_articles
from privatellm.api.schemas import (
    ArticleGenerateRequest,
    ArticleGenerateResponse,
    ArticleListItemResponse,
    ArticleReadResponse,
    KeywordsGenerateRequest,
    KeywordsGenerateResponse,
)

from fastapi import Response


router = APIRouter(prefix="/v1", tags=["articles"])


def get_settings() -> Settings:
    # Ensure dotenv is loaded in API context too.
    load_env()
    return Settings.from_env()


@router.post("/articles:generate", response_model=ArticleGenerateResponse)
def generate_article_endpoint(
    body: ArticleGenerateRequest,
    settings: Settings = Depends(get_settings),
) -> ArticleGenerateResponse:
    article, kw_used = generate_article_with_keywords(
        request=ArticleRequest(
            topic=body.topic,
            primary_keyword=body.primary_keyword,
            secondary_keywords=body.secondary_keywords,
        ),
        settings=settings,
    )

    stored_id: int | None = None
    try:
        stored = create_article(
            settings=settings,
            topic=body.topic,
            content=article,
            primary_keyword=kw_used.primary_keyword,
            secondary_keywords=kw_used.secondary_keywords,
        )
        stored_id = stored.id
    except Exception:
        # Persistence is best-effort: if DB is not configured/running, still return generated content.
        stored_id = None

    return ArticleGenerateResponse(id=stored_id, topic=body.topic, article=article)


@router.get("/articles/{article_id}", response_model=ArticleReadResponse)
def get_article_endpoint(
    article_id: int,
    settings: Settings = Depends(get_settings),
) -> ArticleReadResponse:
    stored = get_article(settings=settings, article_id=article_id)
    if stored is None:
        raise HTTPException(status_code=404, detail="Article not found")
    return ArticleReadResponse(
        id=stored.id,
        topic=stored.topic,
        article=stored.content,
        primary_keyword=stored.primary_keyword,
        secondary_keywords=stored.secondary_keywords,
        created_at=stored.created_at,
    )


@router.get("/articles", response_model=list[ArticleReadResponse])
def list_articles_endpoint(
    limit: int = 50,
    offset: int = 0,
    settings: Settings = Depends(get_settings),
) -> list[ArticleReadResponse]:
    rows = list_articles(settings=settings, limit=limit, offset=offset)
    return [
        ArticleReadResponse(
            id=r.id,
            topic=r.topic,
            article=r.content,
            primary_keyword=r.primary_keyword,
            secondary_keywords=r.secondary_keywords,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.get("/articles:meta", response_model=list[ArticleListItemResponse])
def list_articles_meta_endpoint(
    limit: int = 50,
    offset: int = 0,
    settings: Settings = Depends(get_settings),
) -> list[ArticleListItemResponse]:
    """List articles without returning the full content.

    This is intended for UI "All Articles" pages so they can render quickly and
    fetch each article content only when expanded.
    """

    rows = list_articles(settings=settings, limit=limit, offset=offset)
    return [
        ArticleListItemResponse(
            id=r.id,
            topic=r.topic,
            primary_keyword=r.primary_keyword,
            secondary_keywords=r.secondary_keywords,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("/keywords:generate", response_model=KeywordsGenerateResponse)
def generate_keywords_endpoint(
    body: KeywordsGenerateRequest,
    settings: Settings = Depends(get_settings),
) -> KeywordsGenerateResponse:
    kw = generate_keywords(topic=body.topic, settings=settings)
    return KeywordsGenerateResponse(
        topic=body.topic,
        primary_keyword=kw.primary_keyword,
        secondary_keywords=kw.secondary_keywords,
    )


@router.get("/astro:export", include_in_schema=False)
def export_astro_blog_endpoint(
    settings: Settings = Depends(get_settings),
) -> Response:
    """Export an Astro blog project as a zip.

    The zip contains a full Astro project (source files). After downloading:

      - unzip
      - npm install
      - npm run dev
      - npm run build
    """

    articles_iter = iter_all_articles(settings=settings, page_size=200, max_articles=2000)
    try:
        zip_bytes = build_astro_blog_zip(
            articles=articles_iter,
            options=AstroBlogExportOptions(site_title="Private LLM"),
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Astro export failed: {e}")

    headers = {
        "Content-Disposition": 'attachment; filename="private-llm-astro-blog.zip"',
        "Cache-Control": "no-store",
    }
    return Response(content=zip_bytes, media_type="application/zip", headers=headers)
