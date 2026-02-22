from __future__ import annotations

import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from io import BytesIO

from privatellm.services.astro_blog_export import AstroBlogExportOptions, build_astro_blog_zip_from_template_zip


@dataclass(frozen=True)
class _Article:
    id: int
    topic: str
    content: str
    primary_keyword: str | None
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
        options=AstroBlogExportOptions(site_title="Private LLM"),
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

        # content is added at template's expected location
        assert "src/content/posts/hello-world.mdx" in names

        mdx = zf.read("src/content/posts/hello-world.mdx").decode("utf-8")
        assert "title:" in mdx
        assert "description:" in mdx
        assert "date:" in mdx
        assert "RawHtml" in mdx

        assert "src/components/RawHtml.astro" in names
