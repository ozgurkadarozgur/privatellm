from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi import HTTPException

from privatellm.config import Settings, load_env
from privatellm.services.article_service import ArticleRequest, generate_article_with_keywords, generate_keywords
from privatellm.services.article_repository import (
    create_article,
    get_article,
    list_articles,
    set_article_status,
    soft_delete_article,
    update_article,
)
from privatellm.services.astro_blog_export import AstroBlogExportOptions, build_astro_blog_zip
from privatellm.services.astro_blog_export_repository import iter_all_articles
from privatellm.api.schemas import (
    ArticleGenerateRequest,
    ArticleGenerateResponse,
    ArticleListItemResponse,
    ArticleReadResponse,
    ArticleUpdateRequest,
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

    from typing import Optional

    stored_id: Optional[int] = None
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
        status=stored.status,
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
            status=r.status,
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
            status=r.status,
        )
        for r in rows
    ]


@router.patch("/articles/{article_id}", response_model=ArticleReadResponse)
def update_article_endpoint(
    article_id: int,
    body: ArticleUpdateRequest,
    settings: Settings = Depends(get_settings),
) -> ArticleReadResponse:
    try:
        stored = update_article(
            settings=settings,
            article_id=article_id,
            topic=body.topic,
            content=body.article,
            created_at=body.created_at,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if stored is None:
        raise HTTPException(status_code=404, detail="Article not found")

    return ArticleReadResponse(
        id=stored.id,
        topic=stored.topic,
        article=stored.content,
        primary_keyword=stored.primary_keyword,
        secondary_keywords=stored.secondary_keywords,
        created_at=stored.created_at,
        status=stored.status,
    )


@router.post("/articles/{article_id}:suspend")
def suspend_article_endpoint(
    article_id: int,
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    ok = set_article_status(settings=settings, article_id=article_id, status="suspended")
    if not ok:
        raise HTTPException(status_code=404, detail="Article not found")
    return {"status": "suspended"}


@router.post("/articles/{article_id}:unsuspend")
def unsuspend_article_endpoint(
    article_id: int,
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    ok = set_article_status(settings=settings, article_id=article_id, status="active")
    if not ok:
        raise HTTPException(status_code=404, detail="Article not found")
    return {"status": "active"}


@router.delete("/articles/{article_id}")
def delete_article_endpoint(
    article_id: int,
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    ok = soft_delete_article(settings=settings, article_id=article_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Article not found")
    return {"status": "deleted"}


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
            options=AstroBlogExportOptions(
                site_title="LocalLLM",
                site_description="Offline private AI chat on your device. No cloud. Works offline.",
                # Used for canonical URLs, OG tags, and exported `astro.config.mjs` `site`.
                # Configure via env var: ASTRO_SITE_URL=https://your-domain/
                site_url=settings.astro_site_url or "https://example.com/",
                app_name="LocalLLM",
                app_store_url="https://apps.apple.com/us/app/localllm-offline-private-ai/id6758588902",
                # Hotlink App Store assets (no extra downloads during export).
                app_icon_url=(
                    "https://is1-ssl.mzstatic.com/image/thumb/Purple211/v4/61/86/cb/6186cb8a-2c35-c510-42ef-"
                    "5213c1c6eeff/AppIcon-0-0-1x_U007emarketing-0-11-0-85-220.png/256x256bb.png"
                ),
                screenshot_urls=[
                    "https://is1-ssl.mzstatic.com/image/thumb/PurpleSource211/v4/70/fc/4e/70fc4e42-5c75-a1ac-6e0c-e5b28e71b028/6_1-Frame-en-1.jpg/1284x2778bb.jpg",
                    "https://is1-ssl.mzstatic.com/image/thumb/PurpleSource211/v4/21/20/1b/21201bfb-d078-b1ed-3278-cc8ec82ae4aa/6_1-Frame-en-2.jpg/1284x2778bb.jpg",
                    "https://is1-ssl.mzstatic.com/image/thumb/PurpleSource221/v4/c5/2c/1d/c52c1d34-1306-a1db-476b-62e434aa8988/6_1-Frame-en-3.jpg/1284x2778bb.jpg",
                    "https://is1-ssl.mzstatic.com/image/thumb/PurpleSource221/v4/ea/0a/04/ea0a04b3-79a8-1f5f-bc55-3ff22bf4c669/6_1-Frame-en-4.jpg/1284x2778bb.jpg",
                    "https://is1-ssl.mzstatic.com/image/thumb/PurpleSource211/v4/08/45/71/084571a8-149d-237e-8e98-16bbbbc3682d/6_1-Frame-en-5.jpg/1284x2778bb.jpg",
                ],
            ),
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Astro export failed: {e}")

    headers = {
        "Content-Disposition": 'attachment; filename="localllm-astro-blog.zip"',
        "Cache-Control": "no-store",
    }
    return Response(content=zip_bytes, media_type="application/zip", headers=headers)
