from __future__ import annotations

from privatellm.services.article_repository import _parse_secondary_keywords, _serialize_secondary_keywords


def test_serialize_parse_secondary_keywords_roundtrip() -> None:
    raw = [" local ai ", "", "open source llm", "local ai"]
    ser = _serialize_secondary_keywords(raw)
    assert ser == "local ai,open source llm,local ai"

    parsed = _parse_secondary_keywords(ser)
    assert parsed == ["local ai", "open source llm", "local ai"]


def test_parse_empty() -> None:
    assert _parse_secondary_keywords(None) == []
    assert _parse_secondary_keywords("") == []
