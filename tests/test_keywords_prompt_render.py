from __future__ import annotations


from privatellm.config import Settings
from privatellm.services.article_service import load_keywords_prompt_template
from privatellm.services.article_service import render_keywords_prompt


def test_render_keywords_prompt_replaces_article_title() -> None:
    tpl = "Article title: <ARTICLE_TITLE>"
    out = render_keywords_prompt(template=tpl, topic=" Private LLM ")
    assert out.strip() == "Article title: Private LLM"


def test_default_keywords_prompt_template_is_parameterized() -> None:
    template = load_keywords_prompt_template(Settings(api_key="test"))
    # Template should not have a hard-coded example title.
    assert "What Is a Private LLM?" not in template
    # Template should contain a placeholder for the title.
    assert "<ARTICLE_TITLE>" in template


def test_render_keywords_prompt_requires_topic() -> None:
    tpl = "Article title: <ARTICLE_TITLE>"
    try:
        render_keywords_prompt(template=tpl, topic="  ")
    except ValueError as exc:
        assert "topic" in str(exc)
    else:
        raise AssertionError("Expected ValueError")
