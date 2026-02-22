from __future__ import annotations


from privatellm.services.article_service import render_keywords_prompt


def test_render_keywords_prompt_replaces_topic() -> None:
    tpl = "Topic: <TOPIC>"
    out = render_keywords_prompt(template=tpl, topic=" Private LLM ")
    assert out.strip() == "Topic: Private LLM"


def test_render_keywords_prompt_requires_topic() -> None:
    tpl = "Topic: <TOPIC>"
    try:
        render_keywords_prompt(template=tpl, topic="  ")
    except ValueError as exc:
        assert "topic" in str(exc)
    else:
        raise AssertionError("Expected ValueError")
