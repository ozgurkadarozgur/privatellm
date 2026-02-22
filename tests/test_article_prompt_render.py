from __future__ import annotations


from privatellm.services.article_service import ArticleRequest, render_article_prompt


def test_render_article_prompt_replaces_placeholders() -> None:
    tpl = "Topic:<TOPIC>\nPrimary:<PRIMARY_KEYWORD>\nSecondary:<SECONDARY_KEYWORDS>"
    out = render_article_prompt(
        template=tpl,
        request=ArticleRequest(
            topic=" Private LLM ",
            primary_keyword=" private llm ",
            secondary_keywords=[" local ai ", "open source"],
        ),
    )
    assert "Topic:Private LLM" in out
    assert "Primary:private llm" in out
    assert "Secondary:local ai, open source" in out


def test_render_article_prompt_requires_topic() -> None:
    tpl = "Topic:<TOPIC>"
    try:
        render_article_prompt(template=tpl, request=ArticleRequest(topic="  "))
    except ValueError as exc:
        assert "topic" in str(exc)
    else:
        raise AssertionError("Expected ValueError")
