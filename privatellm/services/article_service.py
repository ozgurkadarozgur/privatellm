from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import importlib.resources

from privatellm.config import Settings
from privatellm.openai_responses import (
    create_json_schema_response,
    create_response,
    extract_output_json,
    extract_output_text,
)


@dataclass(frozen=True)
class ArticleRequest:
    topic: str
    primary_keyword: Optional[str] = None
    secondary_keywords: Optional[list[str]] = None


@dataclass(frozen=True)
class KeywordsResponse:
    primary_keyword: str
    secondary_keywords: list[str]


def _read_text_file(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_article_prompt_template(settings: Settings) -> str:
    """Load the article prompt template.

    Priority:
    1) settings.article_prompt_path (via ARTICLE_PROMPT_PATH)
    2) packaged default at `privatellm/prompts/article_prompt.txt`
    """

    if settings.article_prompt_path:
        return _read_text_file(Path(settings.article_prompt_path))

    pkg_files = importlib.resources.files("privatellm.prompts")
    return (pkg_files / "article_prompt.txt").read_text(encoding="utf-8")


def load_keywords_prompt_template(settings: Settings) -> str:
    """Load the keyword prompt template.

    Currently uses the packaged default at `privatellm/prompts/keywords_prompt.txt`.
    """

    pkg_files = importlib.resources.files("privatellm.prompts")
    return (pkg_files / "keywords_prompt.txt").read_text(encoding="utf-8")


def render_keywords_prompt(*, template: str, topic: str) -> str:
    t = (topic or "").strip()
    if not t:
        raise ValueError("topic must be a non-empty string")
    return template.replace("<ARTICLE_TITLE>", t).strip() + "\n"


def _keywords_json_schema() -> dict[str, object]:
    # Minimal JSON schema to keep compatibility with Responses API.
    return {
        "name": "keywords",
        "strict": True,
        "schema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "primary_keyword": {"type": "string"},
                "secondary_keywords": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                },
            },
            "required": ["primary_keyword", "secondary_keywords"],
        },
    }


def generate_keywords(*, topic: str, settings: Settings) -> KeywordsResponse:
    """Generate primary + secondary keywords for a topic."""

    template = load_keywords_prompt_template(settings)
    prompt = render_keywords_prompt(template=template, topic=topic)

    resp = create_json_schema_response(
        settings=settings,
        input_text=prompt,
        json_schema=_keywords_json_schema(),
    )
    data = extract_output_json(resp)

    primary_keyword = (data.get("primary_keyword") or "").strip()
    secondary_keywords_raw = data.get("secondary_keywords")

    if not primary_keyword:
        raise RuntimeError("Keyword generation failed: missing primary_keyword")
    if not isinstance(secondary_keywords_raw, list) or not secondary_keywords_raw:
        raise RuntimeError("Keyword generation failed: missing secondary_keywords")

    secondary_keywords: list[str] = []
    seen: set[str] = set()
    for item in secondary_keywords_raw:
        if not isinstance(item, str):
            continue
        k = item.strip()
        if not k:
            continue
        lk = k.lower()
        if lk == primary_keyword.lower():
            continue
        if lk in seen:
            continue
        seen.add(lk)
        secondary_keywords.append(k)

    if not secondary_keywords:
        raise RuntimeError("Keyword generation failed: empty secondary_keywords")

    return KeywordsResponse(primary_keyword=primary_keyword, secondary_keywords=secondary_keywords)


def render_article_prompt(*, template: str, request: ArticleRequest) -> str:
    topic = (request.topic or "").strip()
    if not topic:
        raise ValueError("topic must be a non-empty string")

    primary_keyword = (request.primary_keyword or "").strip()
    secondary_keywords = request.secondary_keywords or []
    secondary_keywords_str = ", ".join([k.strip() for k in secondary_keywords if k and k.strip()])

    prompt = template
    prompt = prompt.replace("<TOPIC>", topic)
    prompt = prompt.replace("<PRIMARY_KEYWORD>", primary_keyword)
    prompt = prompt.replace("<SECONDARY_KEYWORDS>", secondary_keywords_str)
    return prompt.strip() + "\n"


def generate_article(*, request: ArticleRequest, settings: Settings) -> str:
    """Generate an article given a request and settings."""

    article, _kw = generate_article_with_keywords(request=request, settings=settings)
    return article


def generate_article_with_keywords(
    *,
    request: ArticleRequest,
    settings: Settings,
) -> tuple[str, KeywordsResponse]:
    """Generate an article and return the keywords used.

    If keywords are missing on the request, they will be generated from the topic.
    """

    primary_keyword = (request.primary_keyword or "").strip() or None
    secondary_keywords = request.secondary_keywords or None
    if not primary_keyword or not secondary_keywords:
        kw = generate_keywords(topic=request.topic, settings=settings)
        if not primary_keyword:
            primary_keyword = kw.primary_keyword
        if not secondary_keywords:
            secondary_keywords = kw.secondary_keywords

    kw_used = KeywordsResponse(
        primary_keyword=primary_keyword or "",
        secondary_keywords=secondary_keywords or [],
    )

    template = load_article_prompt_template(settings)
    prompt = render_article_prompt(
        template=template,
        request=ArticleRequest(
            topic=request.topic,
            primary_keyword=kw_used.primary_keyword,
            secondary_keywords=kw_used.secondary_keywords,
        ),
    )
    resp = create_response(settings=settings, input_text=prompt)
    return extract_output_text(resp), kw_used
