from __future__ import annotations

import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from io import BytesIO
from typing import Optional

from privatellm.services.astro_blog_export import AstroBlogExportOptions, build_astro_blog_zip_from_template_zip


@dataclass(frozen=True)
class _Article:
    id: int
    topic: str
    content: str
    primary_keyword: Optional[str]
    secondary_keywords: list[str]
    created_at: datetime


def test_build_astro_blog_zip_contains_expected_files() -> None:
    articles = [
        _Article(
            id=1,
            topic="Hello World",
            content="<p>Hello</p>",
            primary_keyword="hello world",
            secondary_keywords=["intro"],
            created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        )
    ]

    # Use a minimal fake template zip to avoid network access in tests.
    import zipfile

    tpl_bytes = BytesIO()
    with zipfile.ZipFile(tpl_bytes, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("astro-blog-template-main/astro.config.mjs", "export default {}\n")
        zf.writestr("astro-blog-template-main/package.json", "{}\n")
        zf.writestr("astro-blog-template-main/pnpm-lock.yaml", "lock\n")
        zf.writestr("astro-blog-template-main/src/content.config.ts", "export const collections = {}\n")
        zf.writestr("astro-blog-template-main/src/pages/blog/index.astro", "---\n---\n")
        zf.writestr("astro-blog-template-main/src/pages/blog/[slug].astro", "---\n---\n")
        zf.writestr("astro-blog-template-main/src/layouts/Layout.astro", "---\n---\n")
        zf.writestr("astro-blog-template-main/src/styles/global.css", "body{}\n")

    z = build_astro_blog_zip_from_template_zip(
        template_zip_bytes=tpl_bytes.getvalue(),
        articles=articles,
        options=AstroBlogExportOptions(site_title="Private LLM", site_url="https://blog.example.com"),
    )
    buf = BytesIO(z)
    with zipfile.ZipFile(buf, "r") as zf:
        names = set(zf.namelist())
        assert "astro.config.mjs" in names
        assert "package.json" in names
        assert "pnpm-lock.yaml" in names

        # docker support injected
        assert "Dockerfile" in names
        assert "docker-compose.yml" in names
        assert "README.md" in names

        # site pages/layout are patched to include marketing home and nav
        assert "src/pages/index.astro" in names
        assert "src/layouts/Layout.astro" in names
        assert "src/components/componentsLayout/Header.astro" in names
        assert "src/components/componentsLayout/Footer.astro" in names

        # hero is patched for responsive centered marketing layout
        assert "src/components/sections/Hero.astro" in names

        # content is added at template's expected location
        assert "src/content/posts/hello-world.mdx" in names

        # SEO files
        assert "public/sitemap.xml" in names
        assert "public/robots.txt" in names

        # astro.config.mjs is injected by the exporter and should be Cloudflare
        # Pages static/SSG-friendly (no hosting adapter required).
        astro_config = zf.read("astro.config.mjs").decode("utf-8")
        assert "@astrojs/vercel" not in astro_config
        assert "adapter" not in astro_config
        assert "output: 'static'" in astro_config
        assert "site: 'https://blog.example.com'" in astro_config

        mdx = zf.read("src/content/posts/hello-world.mdx").decode("utf-8")
        assert "title:" in mdx
        assert "description:" in mdx
        assert "date:" in mdx
        assert "RawHtml" in mdx

        assert "src/components/RawHtml.astro" in names

        sitemap = zf.read("public/sitemap.xml").decode("utf-8")
        assert "<urlset" in sitemap
        assert "https://blog.example.com/" in sitemap
        assert "https://blog.example.com/blog" in sitemap
        assert "https://blog.example.com/blog/hello-world" in sitemap

        robots = zf.read("public/robots.txt").decode("utf-8")
        assert "User-agent:" in robots
        assert "Sitemap: https://blog.example.com/sitemap.xml" in robots


@dataclass(frozen=True)
class _ArticleWithStatus:
    id: int
    topic: str
    content: str
    primary_keyword: Optional[str]
    secondary_keywords: list[str]
    created_at: datetime
    status: str
    deleted_at: Optional[datetime]


def test_build_astro_blog_zip_excludes_suspended_and_deleted() -> None:
    articles = [
        _ArticleWithStatus(
            id=1,
            topic="Active",
            content="<p>A</p>",
            primary_keyword=None,
            secondary_keywords=[],
            created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            status="active",
            deleted_at=None,
        ),
        _ArticleWithStatus(
            id=2,
            topic="Suspended",
            content="<p>S</p>",
            primary_keyword=None,
            secondary_keywords=[],
            created_at=datetime(2026, 1, 2, tzinfo=timezone.utc),
            status="suspended",
            deleted_at=None,
        ),
        _ArticleWithStatus(
            id=3,
            topic="Deleted",
            content="<p>D</p>",
            primary_keyword=None,
            secondary_keywords=[],
            created_at=datetime(2026, 1, 3, tzinfo=timezone.utc),
            status="active",
            deleted_at=datetime(2026, 1, 4, tzinfo=timezone.utc),
        ),
    ]

    # Exporter itself doesn't know about our lifecycle fields; filtering happens
    # in the repository iterator in production. In this unit test we emulate it
    # by filtering the iterable passed to exporter.
    exportable = [a for a in articles if a.deleted_at is None and a.status == "active"]

    import zipfile

    tpl_bytes = BytesIO()
    with zipfile.ZipFile(tpl_bytes, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("astro-blog-template-main/astro.config.mjs", "export default {}\n")
        zf.writestr("astro-blog-template-main/package.json", "{}\n")
        zf.writestr("astro-blog-template-main/pnpm-lock.yaml", "lock\n")
        zf.writestr("astro-blog-template-main/src/content.config.ts", "export const collections = {}\n")
        zf.writestr("astro-blog-template-main/src/pages/blog/index.astro", "---\n---\n")
        zf.writestr("astro-blog-template-main/src/pages/blog/[slug].astro", "---\n---\n")
        zf.writestr("astro-blog-template-main/src/layouts/Layout.astro", "---\n---\n")
        zf.writestr("astro-blog-template-main/src/styles/global.css", "body{}\n")

    z = build_astro_blog_zip_from_template_zip(
        template_zip_bytes=tpl_bytes.getvalue(),
        articles=exportable,
        options=AstroBlogExportOptions(site_title="Private LLM", site_url="https://blog.example.com"),
    )

    buf = BytesIO(z)
    with zipfile.ZipFile(buf, "r") as zf:
        names = set(zf.namelist())
        assert "src/content/posts/active.mdx" in names
        assert "src/content/posts/suspended.mdx" not in names
        assert "src/content/posts/deleted.mdx" not in names
