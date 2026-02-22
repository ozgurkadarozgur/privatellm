from __future__ import annotations


from privatellm.openai_responses import extract_output_json


def test_extract_output_json_parses_object() -> None:
    resp = {
        "output": [
            {
                "content": [
                    {"type": "output_text", "text": '{"a": 1, "b": "x"}'},
                ]
            }
        ]
    }
    assert extract_output_json(resp) == {"a": 1, "b": "x"}


def test_extract_output_json_recovers_wrapped_json() -> None:
    resp = {
        "output": [
            {
                "content": [
                    {
                        "type": "output_text",
                        "text": 'Here you go:\n{"primary_keyword": "x", "secondary_keywords": ["y"]}\nThanks',
                    },
                ]
            }
        ]
    }
    assert extract_output_json(resp)["primary_keyword"] == "x"
